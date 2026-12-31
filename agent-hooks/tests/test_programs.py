"""Synthetic programs for the scanner. Nothing in these fixtures is executed."""
from pathlib import Path
import shlex
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from agent_hooks.policy import decide
from test_workloads import event

SENDS = (
    "service.users().drafts().send(body=data).execute()",
    "api = service.users().messages()\napi.send(body=data)",
    "import smtplib; smtp.send_message(message)",
    "import boto3; boto3.client('ses').send_email(Source='a')",
    "import resend; resend.Emails.send({})",
    "argv = ['gws', 'gmail', 'users', 'drafts', 'send']; subprocess.run(argv)",
    "def gws(*a):\n    return subprocess.run(['gws', 'gmail', 'users', *a])\ngws('messages', 'send', '--json', data)",
    "cmd = 'gws gmail +send --to a@example.invalid'; os.system(cmd)",
    "from subprocess import run as launch; launch(['gws', 'gmail', '+send'])",
    "subprocess.run(['bash', '-c', 'gws gmail users drafts send'])",
    "url = 'https://gmail.googleapis.com/gmail/v1/users/me/messages/send'; requests.post(url)",
    "who = 'me'; requests.post(f'https://gmail.googleapis.com/gmail/v1/users/{who}/messages/send')",
    "exec('service.users().drafts().send()')",
    "print(f'{service.users().drafts().send()}')",
    "def main():\n    service.users().drafts().send()\nif __name__ == '__main__':\n    main()",
    "invalid syntax !\nclient.users().drafts().send()",
)
HARMLESS = (
    '"""Example: service.users().drafts().send(body=data)"""\n# gws gmail +send\nprint("Do not call send_email()")',
    "KEYS = {'send', 'notifyGuests'}\nif 'email' in item and KEYS & set(item):\n    raise ValueError('Never send email')",
    "s = open(p).read()\ns = s.replace('gws gmail +send', 'gws gmail +reply')\nopen(p, 'w').write(s)",
    "def rep(old, new):\n    pass\nrep('gws gmail users drafts send', 'x')",
    "import smtplib\nprint(smtplib.__doc__)",
    "import smtplib\ndef deliver():\n    smtp.send_message(m)\nprint('not called')",
    "def gws(*a):\n    return subprocess.run(['gws', 'gmail', 'users', *a])\ngws('drafts', 'create', '--json', data)",
    "subprocess.run(['gws', 'gmail', '+send', '--to', to, '--body', body, '--draft'])",
    "slack.chat.send(message)\nqueue.send(email)",
    "requests.get('https://example.invalid/emails')",
)


class Programs(unittest.TestCase):
    def check(self, source, expected):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "program.py").write_text(source)
            for command in (
                "python3 program.py", "python3 -I -B -c " + shlex.quote(source), "python3 - <<'PY'\n" + source + "\nPY",
                "cat > made.py <<'PY'\n" + source + "\nPY\npython3 made.py",
            ):
                for host in ("claude", "codex", "antigravity"):
                    with self.subTest(host=host, source=source, command=command[:24]):
                        self.assertEqual(decide(host, event(host, root, command), offline=True), expected)
            tool = dict(hook_event_name="PreToolUse", tool_name="python", tool_input={"code": source}, cwd=str(root))
            self.assertEqual(decide("codex", tool, offline=True), expected, source)

    def test_programs_that_send(self):
        for source in SENDS:
            self.check(source, "dry_run")

    def test_programs_that_only_mention_mail(self):
        for source in HARMLESS:
            self.check(source, None)

    def test_javascript(self):
        for source, expected in (
            ("const gmail = google.gmail(); await gmail.users.messages.send({})", "dry_run"),
            ("nodemailer.createTransport({}).sendMail({})", "dry_run"),
            ("execSync('gws gmail users drafts send')", "dry_run"),
            ("spawn('gws', ['gmail', '+send', '--to', to])", "dry_run"),
            ("spawn('gws', ['gmail', '+send', '--to', to, '--draft'])", None),
            ("// gmail.users.messages.send({})\nconst s = 'gmail.users.messages.send({})'", None),
            ("const gmail = google.gmail(); await gmail.users.messages.list({})", None),
            ("client.messages.send({ channel: 1 })", None),
        ):
            with self.subTest(source=source):
                tool = dict(hook_event_name="PreToolUse", tool_name="js", tool_input={"code": source}, cwd="/tmp")
                self.assertEqual(decide("codex", tool, offline=True), expected)


if __name__ == "__main__":
    unittest.main()
