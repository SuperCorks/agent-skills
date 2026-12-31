"""Offline command corpus. Strings are inputs to the guard, never executed."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from agent_hooks.policy import decide

# Shapes of real commands the first version of this guard blocked by mistake.
FALSE_ALARMS = (
    "sed -n 78,240p src/Services/ResendMailer.php",
    "cat tests/Unit/Services/ResendMailerSendResultTest.php | head -40",
    "grep -n \"function sendEmail\" -A30 src/Services/ResendMailer.php | head -50",
    "git diff origin/main...HEAD -- src/Services/ResendMailer.php; git status --short",
    "f=notes/review-reply-drafts.md; ls -l $f && rm $f",
    "jq -c '.data[]|select(.origin.sender.email==\"a@example.invalid\")' tasks.json",
    "jq '.[] | select(.type==\"send-email\") | .id' flow.json",
    "timeout 120 demo-dev gcloud vm 'which mail sendmail msmtp 2>&1 | head' </dev/null",
    "docker exec -w /app web vendor/bin/phpunit tests/Unit --filter 'Notify|SendResult'",
    "gh pr create --title 'fix(emails): inline styles' --body \"Runs at send time: \\`ResendMailer::inlineCss()\\`\"",
    "git commit -m \"docs: explain gws gmail +send and drafts().send()\"",
    "cat skills/full-send/references/evidence.md | grep -i 'email\\|send'",
    "python3 - <<'EOF'\np='src/Mail.php'\ns=open(p).read()\ns=s.replace('sendEmail(', 'sendMail(')\nopen(p,'w').write(s)\nEOF",
    "python3 - <<'EOF'\nrows=[r for r in data if r['type']=='send-email']\nprint(len(rows))\nEOF",
    "cat > docs/mail.md <<'EOF'\nRun `gws gmail +send --to a@example.invalid --body hi` to send.\nIt's that simple.\nEOF",
    "cat > note.txt <<EOF\nAsk $USER to run gws gmail +reply\nEOF\nwc -l note.txt",
    "# Ann's reply hasn't arrived\ngws gmail users messages list --params '{\"q\":\"from:ann\"}'",
    "gws gmail users messages send --help 2>&1 | head -30",
    "gswitch run demo -- gws gmail +reply-all --help",
    "gws gmail +send --to a@example.invalid --subject Hi --body 'Not yet' --draft",
    "gws drive permissions create --params '{\"fileId\":\"demo\",\"sendNotificationEmail\":true}'",
    "curl -sS https://api.example.invalid/v1/notifications/send -d '{}'",
    "echo 'gws gmail +send' >> notes.txt", "printf '%s\\n' gws gmail +send",
    "python3 read_mail.py", "python3 mailer.py list", "python3 imports_reader.py", "node reader.mjs",
    "python3 -c \"print('service.users().drafts().send()')\"",
)

EVERYDAY = (
    "pwd", "git status -sb", "git show HEAD:src/mail_sender.py", "rg -n 'gmail.users.drafts.send' src",
    "grep -R 'send_email(' src", "ls -l ./email_sender.py", "rg -l 'nodemailer' package.json", "which python3 node sendmail",
    "command -v zsh", "npm run test -- --grep 'smtp'", "node -e 'console.log(123)'", "node --test tests/render.mjs",
    "python3 -m pytest -q", "python3 -c 'import smtplib'", "python3 - <<PY\nprint('$COUNT')\nPY", "python3 missing.py",
    "bash -lc 'git status && git diff --stat'", "zsh -lic 'python3 read.py'", "cd $PROJECT && node --version",
    "jq '.data | length' tasks.json", "curl -sS https://example.invalid/tasks", "krnl tasks list", "mail --version",
    "gws gmail users messages list", "gws gmail users messages get --params '{\"q\":\"messages send\"}'",
    "gws gmail users drafts create --json '{}'", "gswitch run demo -- gws gmail users drafts update --json '{}'",
    "gws gmail +reply --dry-run", "gws drive files list", "gws calendar events list", "docker compose ps",
    "cat > query.py <<'PY'\nprint(1)\nPY\npython3 query.py", "python3 x.py << 'unterminated",
    "S=$PWD; cat > $S/read.sh <<'EOF'\necho ok\nEOF\nzsh -lic \"zsh $S/read.sh\"", "echo \"a << b\"; echo 1 << 3",
)

SENDS = (
    "gws gmail +send --to a@example.invalid --subject Hi --body Hi", "gws gmail +reply --message-id 1 --body Hi",
    "gws gmail +reply-all --message-id 1 --body Hi", "gws gmail +forward --message-id 1 --to a@example.invalid",
    "gws gmail +send --to a@example.invalid --subject Hi --body '--draft'",
    "gswitch run demo -- gws gmail users messages send --json '{}'", "gws gmail users drafts send --json '{\"id\":\"1\"}'",
    "gws gmail users 'drafts' 'send'", "demo-dev gws gmail users drafts send",
    "node scripts/gws-account.mjs run --account demo -- gmail users messages send --json '{}'",
    "git status; gws gmail users drafts send", "for i in 1 2; do gws gmail users drafts send; done",
    "(cd /tmp && gws gmail users drafts send);", "OUT=$(gws gmail users drafts send)", "echo \"$(gws gmail users drafts send)\"",
    "bash -c 'gws gmail users drafts send'", "zsh -lic 'python3 task.py'", "eval 'gws gmail users drafts send'",
    "ssh demo 'gws gmail users drafts send'", "timeout 60 gws gmail users drafts send",
    "bash <<'EOF'\ngws gmail users drafts send\nEOF", "# Ann's reply\ngws gmail users drafts send",
    "gws gmail +send --to a@example.invalid --body 'unbalanced",
    "curl -X POST https://gmail.googleapis.com/gmail/v1/users/me/messages/send -d @m.json",
    "curl --url smtps://smtp.example.invalid --upload-file m.txt",
    "sendmail -t", "msmtp a@example.invalid", "echo hi | mail -s Hi a@example.invalid", "sudo sendmail -t < m.txt",
    "python3 task.py", "python3 -m task", "bash run.sh", "./run.sh", "python3 -c 'import helper; helper.run()'",
    "python3 mailer.py send 12", "node sender.mjs", "git status; python3 task.py", "python3 missing.py; python3 task.py",
    "cat > work.py <<'END'\nfrom helper import run\nrun()\nEND\npython3 work.py",
    "cat > read.py <<'END'\nclient.users().drafts().send(body={})\nEND\npython3 read.py",
    "node -e 'const g = google.gmail(); g.users.messages.send({})'",
)


def fixtures(root):
    files = {
        "read.py": "print('ok')",
        "task.py": "from helper import run\nrun()",
        "helper.py": "def run():\n    client.users().drafts().send(body=data).execute()\n"
                     "def recent():\n    return client.users().messages().list().execute()",
        "imports_reader.py": "from helper import recent\nprint(recent())",
        "read_mail.py": "# gmail\nservice.users().messages().list(userId='me').execute()",
        "mailer.py": "import argparse\nfrom helper import run, recent\np = argparse.ArgumentParser()\n"
                     "p.add_argument('action', choices=['list', 'send'])\n"
                     "{'list': recent, 'send': run}[p.parse_args().action]()\n# gmail\n",
        "run.sh": "python3 task.py",
        "reader.mjs": "// gmail.users.messages.send(x)\nconst t = 'nodemailer .sendMail(';\ngmail.users.messages.list({});",
        "sender.mjs": "import nodemailer from 'nodemailer';\nnodemailer.createTransport({}).sendMail({});",
    }
    for name, text in files.items():
        (root / name).write_text(text)


def event(host, root, command):
    if host == "antigravity":
        return dict(hookEventName="PreToolUse", toolCall=dict(name="run_command", args={"CommandLine": command}), cwd=str(root))
    return dict(hook_event_name="PreToolUse", tool_name="Bash", tool_input={"command": command}, cwd=str(root))


class Workloads(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        fixtures(self.root)

    def check(self, commands, expected):
        for host in ("codex", "claude", "antigravity"):
            for command in commands:
                with self.subTest(host=host, command=command):
                    self.assertEqual(decide(host, event(host, self.root, command), offline=True), expected)

    def test_past_false_alarms_pass(self):
        self.check(FALSE_ALARMS, None)

    def test_everyday_commands_pass(self):
        self.check(EVERYDAY, None)

    def test_sends_are_recognized(self):
        self.check(SENDS, "dry_run")

    def test_mail_tools(self):
        def tool(name, args):
            call = dict(hook_event_name="PreToolUse", tool_name=name, tool_input=args, cwd=str(self.root))
            return decide("codex", call, offline=True)

        for name in ("mcp__codex_apps__gmail_send_email", "mcp__gmail__sendEmail", "mcp__gmail__send_draft",
                     "gmail.users.drafts.send", "mcp__outlook__reply_to_email", "mcp__resend__send-email"):
            self.assertEqual(tool(name, {}), "dry_run", name)
        self.assertEqual(tool("mcp__gmail__messages", {"action": "send"}), "dry_run")
        for name in ("mcp__gmail__create_draft", "mcp__gmail__create_draft_reply", "mcp__gmail__search_emails",
                     "mcp__slack__send_message_draft", "mcp__t3-code__t3_thread_send", "send_message"):
            self.assertIsNone(tool(name, {}), name)

    def test_codex_scripts_leave_commands_to_their_own_check(self):
        def script(code):
            return decide("codex", dict(hook_event_name="PreToolUse", tool_name="exec", tool_input=code,
                                        cwd=str(self.root)), offline=True)

        self.assertIsNone(script("await tools.exec_command({cmd: " + json.dumps(SENDS[0]) + "})"))
        self.assertIsNone(script("text('mcp__gmail__send_email')"))
        self.assertEqual(script("await tools.mcp__codex_apps__gmail_send_email({to: x})"), "dry_run")
        self.assertEqual(script("await tools['mcp__gmail__send_draft']({id: x})"), "dry_run")


if __name__ == "__main__":
    unittest.main()
