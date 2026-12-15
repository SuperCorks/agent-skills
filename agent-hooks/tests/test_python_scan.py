"""Synthetic programs for the scanner. Nothing in these fixtures is executed."""
import json
from pathlib import Path
import shlex
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from agent_hooks.policy import decide
from test_workloads import event


VALIDATOR = '''
OUTBOUND_KEYS = {"send", "sendNow", "notifyGuests", "postComment", "postReply"}
CHANNELS = {"email", "slack"}
def validate(item, send=False):
    if send:
        raise ValueError("outbound")
    for key in OUTBOUND_KEYS & set(item):
        raise ValueError(f"{key} is outbound. Never send email here")
    if item.get("kind") == "reply":
        print("Reject reply")
validate({})
'''


class PythonScan(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        context = patch("agent_hooks.intent.intent_messages", return_value=[
            ("assistant", "Check email and tasks"), ("user", "all")])
        context.start()
        self.addCleanup(context.stop)

    def launches(self, source):
        (self.root / "validate.py").write_text(source)
        (self.root / "runner.py").write_text("import validate")
        yield "python3 validate.py changes.json --approved A1"
        yield "python3 runner.py"
        yield "python3 -c " + shlex.quote(source)
        yield "python3 -I -B -c " + shlex.quote(source)
        yield "python3 - <<'PY'\n" + source + "\nPY"
        yield "cat > generated.py <<'PY'\n" + source + "\nPY\npython3 generated.py"

    def check_program(self, source, *, blocked):
        for command in self.launches(source):
            for host in ("claude", "codex", "antigravity"):
                with self.subTest(host=host, command=command.splitlines()[0][:50]):
                    transport = Mock(side_effect=AssertionError("unexpected classification"))
                    result = decide(host, event(host, self.root, command), transport=transport)
                    self.assertEqual(result is not None, blocked, result)
                    transport.assert_not_called()
        transport = Mock(side_effect=AssertionError("unexpected classification"))
        tool = dict(hook_event_name="PreToolUse", tool_name="python",
                    tool_input={"code": source}, cwd=str(self.root))
        self.assertEqual(decide("codex", tool, transport=transport) is not None, blocked)
        transport.assert_not_called()

    def test_validation_data_does_not_trigger_classification(self):
        self.check_program(VALIDATOR, blocked=False)

    def test_examples_are_not_calls(self):
        self.check_program('''"""Example: service.users().drafts().send(body=data)"""
# gws gmail +send is outside this workflow
print("Do not call send_email()")
''', blocked=False)

    def test_delivery_operations_are_still_blocked(self):
        for code in (
            "service.users().drafts().send(body=data).execute()",
            "import smtplib; smtp.send_message(message)",
            "argv = ['gws', 'gmail', 'users', 'drafts', 'send']; subprocess.run(argv)",
            "cmd = 'gws gmail +send'; os.system(cmd)",
            "args = ['gws', 'gmail', '+send']; custom_wrapper(args)",
            "from subprocess import run as launch; launch(['gws','gmail','+send'])",
            "command = 'gws gmail +send'; alias = command; launcher(alias)",
            "url = 'https://gmail.googleapis.com/gmail/v1/users/me/messages/send'; requests.post(url)",
            "exec('service.users().drafts().send()')",
            "print(f'{service.users().drafts().send()}')",
        ):
            with self.subTest(code=code):
                self.check_program(VALIDATOR + code, blocked=True)

    def test_unparsable_python_still_checks_for_concrete_sends(self):
        self.check_program("invalid syntax !\nclient.users().drafts().send()", blocked=True)

    def test_dynamic_command_argument_is_still_evidence(self):
        source = "from subprocess import run as launch\ncmd = ['notify', '--recipient']\nlaunch(cmd)"
        for cmd in self.launches(source):
            transport = Mock(side_effect=TimeoutError())
            self.assertEqual(decide("claude", event("claude", self.root, cmd),
                                    transport=transport), "intent_service")
            transport.assert_called_once()

    def test_real_notification_still_gets_classified(self):
        for cmd in self.launches(VALIDATOR + "client.notifyGuests()"):
            transport = Mock(side_effect=TimeoutError())
            self.assertEqual(decide("claude", event("claude", self.root, cmd),
                                    transport=transport), "intent_service")
            transport.assert_called_once()
            self.assertNotIn("OUTBOUND_KEYS", json.dumps(transport.call_args.args))
