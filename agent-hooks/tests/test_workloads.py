"""Offline decision corpus. Strings are inputs to the guard, never executed."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from agent_hooks.policy import check


SILENT_SHARE = """gws drive permissions create --params '{"fileId":"demo","sendNotificationEmail":false}'"""
SHARE_LOOP = r'''
F=demo
for e in one@example.invalid two@example.invalid three@example.invalid; do
  gswitch run demo -- gws drive permissions create --params "{\"fileId\":\"$F\",\"sendNotificationEmail\":false,\"fields\":\"type,role,emailAddress\"}" --json "{\"type\":\"user\",\"role\":\"writer\",\"emailAddress\":\"$e\"}" 2>&1 | grep -v keyring
done
gswitch run demo -- gws drive permissions list --params "{\"fileId\":\"$F\"}"
python3 -m json.tool note.json | cut -c1-1500
'''

EVERYDAY = (
    "pwd", "git status -sb", "git diff --stat", "git diff -- src/app.py",
    "git log -5 --oneline", "git show HEAD:src/mail_sender.py", "git branch --all",
    "rg -n 'gmail.users.drafts.send' src", "grep -R 'send_email(' src",
    "cat tests/test_send_email.py", "ls -l ./email_sender.py", "rg 'smtp' docs",
    "rg -l 'nodemailer' package.json", "rg -n 'python3' scripts", "which python3 node",
    "command -v zsh", "type bash", "ls -la", "ls node package.json", "head README.md",
    "wc -l src/app.py", "find . -name '*.py'", "du -sh .", "date -u", "uname -a",
    "npm ci --ignore-scripts", "npm test", "npm run build", "npm run lint",
    "npx tsc --noEmit", "pnpm exec prettier --check .", "node --version",
    "node --test tests/render.mjs", "node -p process.version", "node ./tools/build.js",
    "npm run test -- --grep 'smtp'", "node -e 'console.log(123)'", "node --check app.js",
    "python3 --version", "python3 -m pytest -q", "python3 -m compileall src",
    "python3 -c 'print(42)'", "python3 ./tools/generate_report.py", "python3 $TMPDIR/export.py",
    "python3 -B -m unittest discover", "python3 -m json.tool", "python3 read.py",
    "python3 -c 'import socket; print(socket.gethostname())'", "python3 -c 'import smtplib'",
    "python3 - <<'PY'\nprint(123)\nPY", "python3 - <<PY\nprint('$COUNT')\nPY",
    "bash ./scripts/verify.sh", "sh ./scripts/preflight.sh", "zsh -lic 'pwd'",
    "bash -lc 'git status && git diff --stat'", "zsh -lic 'python3 read.py'",
    "cd $PROJECT && node --version", "cd $ROOT && cat instructions.md",
    "cd $WORKSPACE && python3 -m unittest", "S=$PWD; python3 $S/read.py",
    "jq '.data | length' tasks.json", "jq -r '.tasks[].title' tasks.json | head",
    "curl -sS https://example.invalid/tasks", "curl -sS https://example.invalid/projects | jq .",
    "krnl tasks list", "krnl tracks get sample", "gh pr view 12 --json state",
    "gh run list --limit 4", "gh issue list", "gh api repos/example/demo/commits",
    "gws gmail users messages list", "gws gmail users messages get",
    "gws gmail users drafts list", "gws gmail users drafts create --json '{}'",
    "gswitch run demo -- gws gmail users drafts update --json '{}'",
    "gws gmail +send --draft", "gws gmail +reply --dry-run",
    "gws drive files list", "gws calendar events list", "gws docs documents get",
    "gws sheets spreadsheets get", "gswitch run demo -- gws drive files get",
    SILENT_SHARE, SHARE_LOOP, SILENT_SHARE.replace(":false", ": false"),
    SILENT_SHARE.replace("--params ", "--params="),
    SILENT_SHARE.replace("--params", "\\\n  --params"),
    "docker compose ps", "docker compose logs --tail 20", "go test ./...",
    "cargo check", "ruby -v", "terraform fmt -check", "swift test", "make test",
    "git status; python3 $TMPDIR/read.py", "cat > query.py <<'PY'\nprint(1)\nPY\npython3 query.py",
    "S=$PWD; cat > $S/read.sh <<'EOF'\necho ok\nEOF\nzsh -lic \"zsh $S/read.sh\"",
)

SENDS = (
    *(SILENT_SHARE.replace("false", value) for value in (
        "true", '"false"', "0", "null", "$flag", 'true,"sendNotificationEmail":false',
    )),
    SILENT_SHARE.replace("drive permissions create", "other operation"),
    SILENT_SHARE.replace("--params", "--json"),
    SILENT_SHARE.replace("false", "false,"),
    SILENT_SHARE + "; " + SILENT_SHARE.replace("false", "true"),
    SILENT_SHARE + " && gws gmail users drafts send",
    SILENT_SHARE + "; python3 task.py",
    SILENT_SHARE.replace('"demo"', '"send_email"'),
    "gws gmail +send", "gws gmail +reply", "gws gmail +forward",
    "gswitch run demo -- gws gmail users messages send", "gws gmail users drafts send",
    "gws gmail users 'drafts' 'send'", "curl https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
    "python3 task.py", "python -m task", "bash run.sh", "zsh -lic 'python3 task.py'",
    "python3 -c 'import helper'", "python3 -c 'import smtplib; smtplib.SMTP().send_message(msg)'",
    "node -e 'transport.sendMail(msg)'", "sendmail -t", "msmtp -t",
    "rg hello src && python3 task.py", "git status; python3 task.py",
    "python3 missing.py; python3 task.py", "python3 missing.py && bash run.sh",
    "cat > work.py <<'END'\nimport helper\nEND\npython3 work.py",
    "python3 ./gmail_send.py", "python3 ./send_email.py", "python3 $DIR/mail_dispatch.py --send",
)


def fixtures(root):
    (root / "read.py").write_text("print('ok')")
    (root / "task.py").write_text("from helper import run\nrun()")
    (root / "helper.py").write_text("def run():\n    client.users().drafts().send(body=data).execute()")
    (root / "run.sh").write_text("python3 task.py")


def event(host, root, command, embedded=False):
    name, args = "Bash", {"command": command}
    if embedded:
        name, args = "exec", {"code": "await tools.exec_command({cmd:" + json.dumps(command) + "})"}
    elif host == "antigravity":
        name, args = "run_command", {"CommandLine": command}
    if host == "antigravity":
        return dict(hookEventName="PreToolUse", toolCall=dict(name=name, args=args), cwd=str(root))
    return dict(hook_event_name="PreToolUse", tool_name=name, tool_input=args, cwd=str(root))


class Workloads(unittest.TestCase):
    @patch("agent_hooks.intent.intent_messages", return_value=[("assistant", "Email guard saw a send")])
    def test_routine_work_does_not_depend_on_jev(self, messages):
        self.check_corpus()
        messages.assert_not_called()

    def test_offline_corpus(self):
        self.check_corpus()

    def check_corpus(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fixtures(root)
            transport = Mock(side_effect=AssertionError("unexpected network request"))
            for host in ("codex", "claude", "antigravity"):
                for embedded in (False, True):
                    for group, expected in ((EVERYDAY, True), (SENDS, False)):
                        for cmd in group:
                            with self.subTest(host=host, embedded=embedded, cmd=cmd):
                                self.assertEqual(check(host, event(host, root, cmd, embedded),
                                                       transport=transport), expected)
            transport.assert_not_called()
