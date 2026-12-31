"""Synthetic transcripts only. No host, mailbox or service access."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import hook
from agent_hooks.policy import decide

HOSTS = ("codex", "claude", "antigravity")
BODY = "Hi Ann,\n\nHere's the direct link: https://example.invalid/#signup\nIt's open to everyone after Sunday night.\n\nThanks,\nSam"
SHOWN = "Reply to Ann (reply all):\n\n" + "\n".join("> " + line for line in BODY.split("\n")) + "\n\n**Should I send it?**"
NEW = ("To: ann@example.invalid\nCc: bo@example.invalid\nSubject: Sign-up link\n\n" + BODY + "\n\nShould I send it?")
REPLY = "gswitch run demo -- gws gmail +reply-all --message-id m1 --body " + shlex.quote(BODY)
SEND = ("gws gmail +send --to ann@example.invalid --cc 'Bo <bo@example.invalid>' --subject 'Sign-up link' --body "
        + shlex.quote(BODY))
START = datetime(2026, 1, 5, 12, tzinfo=timezone.utc)


class Guard(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.transcript = self.root / "brain/session/.system_generated/logs/transcript_full.jsonl"
        self.transcript.parent.mkdir(parents=True)

    def rows(self, host, turns):
        """Each turn is (role, text), or ("ran", command, succeeded)."""
        rows = [{"type": "session_meta", "payload": {"id": "session"}}] if host == "codex" else []
        for n, (role, text, *rest) in enumerate(turns):
            stamp = (START + timedelta(minutes=n)).isoformat()
            if role == "ran":
                rows += self.ran(host, text, rest[0], stamp, str(n))
            elif host == "codex":
                meta = {"content_item_kinds": ["user.text"]} if role == "user" else {}
                part = {"type": "input_text" if role == "user" else "output_text", "text": text}
                rows.append(dict(type="response_item", timestamp=stamp, payload=dict(
                    type="message", role=role, content=[part], internal_chat_message_metadata_passthrough=meta)))
            elif host == "claude":
                row = dict(type=role, timestamp=stamp, sessionId="session", message={
                    "role": role, "content": text if role == "user" else [{"type": "text", "text": text}]})
                if role == "user":
                    row.update(entrypoint="t3-code", rowSource="local", promptSource="sdk", userType="external")
                rows.append(row)
            elif role == "user":
                rows.append(dict(status="DONE", created_at=stamp, type="USER_INPUT", source="USER_EXPLICIT",
                                 content=f"<USER_REQUEST>\n{text}\n</USER_REQUEST>\n<ADDITIONAL_METADATA>\n</ADDITIONAL_METADATA>"))
            else:
                rows.append(dict(status="DONE", created_at=stamp, type="PLANNER_RESPONSE", source="MODEL", content=text))
        return rows

    def ran(self, host, command, succeeded, stamp, identity):
        if host == "claude":
            return [
                dict(type="assistant", timestamp=stamp, message={"content": [
                    {"type": "tool_use", "id": identity, "name": "Bash", "input": {"command": command}}]}),
                dict(type="user", timestamp=stamp, toolUseResult={}, message={"content": [
                    {"type": "tool_result", "tool_use_id": identity, "is_error": not succeeded, "content": "x"}]})]
        code = "text(await tools.exec_command({cmd:" + json.dumps(command) + "}))"
        output = [{"type": "input_text", "text": "Script completed" if succeeded else "Script failed"}]
        return [
            dict(type="response_item", timestamp=stamp, payload=dict(
                type="custom_tool_call", name="exec", call_id=identity, input=code)),
            dict(type="response_item", timestamp=stamp, payload=dict(
                type="custom_tool_call_output", call_id=identity, output=output))]

    def decide(self, host, command, turns=None, rows=None, **extra):
        rows = self.rows(host, turns) if rows is None else rows
        self.transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
        if host == "antigravity":
            event = dict(hookEventName="PreToolUse", conversationId="session", rootConversationId="session",
                         transcriptPath=str(self.transcript), cwd=str(self.root),
                         toolCall=dict(name="run_command", args={"CommandLine": command}))
        else:
            tool = extra.pop("tool", None) or ("Bash", {"command": command})
            event = dict(hook_event_name="PreToolUse", tool_name=tool[0], tool_input=tool[1], tool_use_id="now",
                         session_id="session", transcript_path=str(self.transcript), cwd=str(self.root))
        return decide(host, event | extra)

    def expect(self, reason, command, *turns, hosts=HOSTS):
        for host in hosts:
            with self.subTest(host=host, command=command[:60], turns=[t[1][-40:] for t in turns]):
                self.assertEqual(self.decide(host, command, turns), reason)

    def test_plain_approvals_send_replies_and_new_emails(self):
        for words in ("Send it", "Send the email now", "I approve you sending the email", "Yes"):
            self.expect(None, REPLY, ("assistant", SHOWN), ("user", words))
            self.expect(None, SEND, ("assistant", NEW), ("user", words))

    def test_approval_outlives_failed_attempts_and_status_messages(self):
        self.expect(None, REPLY, ("assistant", SHOWN), ("user", "Send it"), ("assistant", "The first try failed."),
                    ("ran", REPLY, False), ("assistant", "Trying again."), hosts=("codex", "claude"))
        self.expect(None, REPLY, ("assistant", SHOWN), ("user", "What time is it there?"), ("assistant", "9 am."),
                    ("user", "Send it"))

    def test_sending_needs_the_users_latest_word(self):
        for words in ("Looks good", "remove the PDF and let's send the Google Docs with public sharing", "Full send this",
                      "Wait, don't send it", "Update the draft to drop the second paragraph"):
            self.expect("confirmation", REPLY, ("assistant", SHOWN), ("user", words))
        self.expect("confirmation", REPLY, ("assistant", SHOWN), ("user", "Send it"), ("assistant", "Sending."),
                    ("user", "Actually, ask Bo first"))
        self.expect("context", REPLY, ("assistant", SHOWN))

    def test_only_the_version_the_user_saw(self):
        changed = REPLY.replace("Sunday", "Monday")
        self.expect("changed", changed, ("assistant", SHOWN), ("user", "Send it"))
        # Showing a new version after the approval doesn't approve it.
        self.expect("changed", changed, ("assistant", SHOWN), ("user", "Send it"),
                    ("assistant", SHOWN.replace("Sunday", "Monday")))
        self.expect("superseded", REPLY, ("assistant", SHOWN), ("user", "Say Monday instead"),
                    ("assistant", SHOWN.replace("Sunday", "Monday")), ("user", "Send it"))
        self.expect(None, changed, ("assistant", SHOWN), ("user", "Say Monday instead"),
                    ("assistant", SHOWN.replace("Sunday", "Monday")), ("user", "Send it"))
        self.expect("changed", SEND.replace("Sign-up link", "Invoice"), ("assistant", NEW), ("user", "Send it"))

    def test_an_unrelated_second_draft_does_not_supersede_the_first(self):
        second = "Draft 2, to Cy:\n\n> Hi Cy,\n>\n> The invoice is attached. Could you pay it by Friday?\n>\n> Thanks,\n> Sam\n\nSend both?"
        self.expect(None, REPLY, ("assistant", SHOWN), ("assistant", second), ("user", "send both"))

    def test_everyone_who_gets_it_was_shown(self):
        extra = SEND.replace("--to ann", "--to x@example.invalid,ann")
        self.expect("recipients", extra, ("assistant", NEW), ("user", "Send it"))
        self.expect("recipients", SEND + " --bcc x@example.invalid", ("assistant", NEW), ("user", "Send it"))
        self.expect(None, SEND + " --bcc x@example.invalid", ("assistant", NEW),
                    ("user", "Send it and bcc x@example.invalid"))
        self.expect("recipients", extra, ("assistant", "Contacts: x@example.invalid"), ("assistant", NEW), ("user", "Send it"))
        quiet = SHOWN.replace(" (reply all)", "")
        self.expect("recipients", REPLY, ("assistant", quiet), ("user", "Send it"))
        self.expect(None, REPLY.replace("+reply-all", "+reply"), ("assistant", quiet), ("user", "Send it"))
        forward = "gws gmail +forward --message-id m1 --to ann@example.invalid"
        self.expect(None, forward, ("assistant", "Forward Bo's email to ann@example.invalid?"), ("user", "Forward it"))
        self.expect("recipients", forward, ("assistant", "Forward Bo's email to Ann?"), ("user", "Forward it"))

    def test_try_again_keeps_the_approval_it_follows(self):
        refused = [("assistant", SHOWN), ("user", "Send it"), ("assistant", "The guard refused it. Nothing was sent.")]
        self.expect(None, REPLY, *refused, ("user", "Try again"))
        self.expect(None, REPLY, *refused, ("user", "Try again"), ("assistant", "It failed again."), ("user", "retry"))
        self.expect(None, REPLY, *refused, ("ran", REPLY, False), ("user", "Try again"), hosts=("codex", "claude"))
        # Never approved, already sent, or no longer the approved email.
        self.expect("confirmation", REPLY, ("assistant", SHOWN), ("user", "Try again"))
        self.expect("confirmation", REPLY, ("user", "Try again"), ("assistant", SHOWN), ("user", "Try again"))
        self.expect("confirmation", REPLY, *refused, ("user", "Ask Bo first"), ("assistant", "Asked."), ("user", "Try again"))
        self.expect("sent", REPLY, *refused, ("ran", REPLY, True), ("user", "Try again"), hosts=("codex", "claude"))
        newer = ("assistant", SHOWN.replace("Sunday", "Monday"))
        self.expect("changed", REPLY.replace("Sunday", "Monday"), *refused, newer, ("user", "Try again"))
        self.expect("superseded", REPLY, *refused, newer, ("user", "Try again"))
        self.expect(None, REPLY, *refused, ("assistant", "Same text as before:\n\n" + SHOWN), ("user", "Try again"))

    def test_a_reply_to_all_keeps_everyone_shown_in_cc(self):
        def shown(cc):
            return "assistant", "**Reply to all**\n\n**To:** ann@example.invalid\n" + cc + "\n\n" + SHOWN

        listed = shown("**Cc:** bo@example.invalid, Cy <cy@example.invalid>, Di@example.invalid")
        few, everyone = REPLY + " --cc di@example.invalid", REPLY + " --cc di@example.invalid,bo@example.invalid,cy@example.invalid"
        self.expect("left_out", few, listed, ("user", "Send it"))
        self.expect("left_out", few, listed, ("user", "Send it"), ("assistant", "Refused."), ("user", "Try again"))
        self.expect("left_out", few, shown("Cc:\n- bo@example.invalid\n- di@example.invalid"), ("user", "Send it"))
        self.expect("left_out", few, shown("| Cc | bo@example.invalid, di@example.invalid |"), ("user", "Send it"))
        self.expect(None, everyone, listed, ("user", "Send it"))
        self.expect(None, REPLY + " --cc bo@example.invalid,cy@example.invalid --bcc di@example.invalid", listed, ("user", "Send it"))
        # gws can lose the original list, so leaving --cc out isn't safe either.
        self.expect("left_out", REPLY, listed, ("user", "Send it"))
        # Nothing to compare, or the user changed the list.
        self.expect(None, REPLY, shown("Cc: Bo and Cy"), ("user", "Send it"))
        self.expect(None, REPLY, shown("**Cc:** (none)"), ("user", "Send it"))
        self.expect(None, REPLY, listed, ("user", "Send it without Bo"))
        self.expect(None, few, ("assistant", "Adding di@example.invalid. " + SHOWN), ("user", "Send it"))
        self.expect(None, few, shown("Cc: Bo, Cy, di@example.invalid"), ("user", "Send it"))
        self.expect(None, few, listed, ("user", "Send it, but drop Bo and Cy"))
        other = ("assistant", "Draft 2\nCc: ed@example.invalid\n\n> Hi Ed,\n>\n> The invoice is attached.\n\nSend both?")
        self.expect(None, everyone, listed, other, ("user", "Send both"))

    def test_attachments_are_named_and_unchanged(self):
        path = self.root / "report.pdf"
        path.write_text("v1")
        os.utime(path, (START.timestamp() - 60,) * 2)
        named = SHOWN.replace("Should I", "Attached: report.pdf. Should I")
        command = REPLY + " -a report.pdf"
        self.expect(None, command, ("assistant", named), ("user", "Send it"))
        self.expect("attachments", command, ("assistant", SHOWN), ("user", "Send it"))
        os.utime(path, (START.timestamp() + 3600,) * 2)
        self.expect("attachments", command, ("assistant", named), ("user", "Send it"))
        path.unlink()
        self.expect("attachments", command, ("assistant", named), ("user", "Send it"))

    def test_one_approval_sends_an_email_once(self):
        turns = [("assistant", SHOWN), ("user", "Send it"), ("ran", REPLY, True)]
        self.expect("sent", REPLY, *turns, hosts=("codex", "claude"))
        self.expect(None, REPLY, *turns, ("user", "Send it again"), hosts=("codex", "claude"))

    def test_ways_to_pass_the_text(self):
        turns = ("assistant", SHOWN), ("user", "Send it")
        (self.root / "body.txt").write_text(BODY + "\n")
        base = "gws gmail +reply-all --message-id m1 --body "
        quoted = '"' + BODY.replace('"', '\\"') + '"'
        for command in (
            base + quoted, base.replace("--body ", "--body=") + shlex.quote(BODY),
            base + "\"$(cat <<'EOF'\n" + BODY + "\nEOF\n)\"", base + '"$(cat body.txt)"', base + '"$(< body.txt)"',
            "BODY=$(cat body.txt)\n" + base + '"$BODY"', "BODY=$(cat <<'EOF'\n" + BODY + "\nEOF\n)\n" + base + '"${BODY}"',
            "D=$PWD; " + base + '"$(cat "$D/body.txt")"', base + shlex.quote(BODY) + " 2>&1 | tail -5",
            "cat > new.txt <<'EOF'\n" + BODY + "\nEOF\n" + base + '"$(cat new.txt)"',
            "# Ann's reply\n" + base + "$'" + BODY.replace("'", "\\'").replace("\n", "\\n") + "'",
            base + shlex.quote("<p>" + BODY.replace("\n", "<br>") + "</p>") + " --html",
        ):
            self.expect(None, command, *turns, hosts=("claude",))

    def test_text_the_guard_cannot_read(self):
        turns = ("assistant", SHOWN), ("user", "Send it")
        (self.root / "body.txt").write_text(BODY)
        base = "gws gmail +reply-all --message-id m1 --body "
        for command in (
            base + '"$UNKNOWN"', base + '"$(python3 make.py)"', "python3 make.py; " + base + '"$(cat body.txt)"',
            "echo x > body.txt; " + base + '"$(cat body.txt)"', base + "''", base + "Hi --surprise yes",
            "gws gmail users drafts send --json '{\"id\":\"d1\"}'",
        ):
            self.expect("unreadable", command, *turns, hosts=("claude",))
        link = BODY.replace("https://example.invalid/#signup", '<a href="https://other.invalid">https://example.invalid/#signup</a>')
        self.expect("changed", base + shlex.quote(link) + " --html", *turns)

    def test_inline_mail_tool(self):
        args = {"to": "ann@example.invalid", "cc": ["bo@example.invalid"], "subject": "Sign-up link",
                "payload": {"mime_type": "text/plain", "body": {"content": BODY}}}
        rows = self.rows("codex", [("assistant", NEW), ("user", "Send it")])
        name = "mcp__codex_apps__gmail_send_email"
        self.assertIsNone(self.decide("codex", "", rows=rows, tool=(name, args)))
        self.assertEqual(self.decide("codex", "", rows=rows, tool=(name, args | {"hidden": 1})), "unreadable")
        self.assertEqual(self.decide("codex", "", rows=rows, tool=("mcp__gmail__send_draft", {"id": "d"})), "unreadable")

    def test_another_mail_tool_keeps_the_original_cc(self):
        said = "**Reply to all**\nCc: bo@example.invalid, cy@example.invalid\n\n" + SHOWN
        rows = self.rows("codex", [("assistant", said), ("user", "Send it")])
        tool, args = "mcp__gmail__reply_all_email", {"message_id": "m1", "body": BODY}
        self.assertIsNone(self.decide("codex", "", rows=rows, tool=(tool, args)))
        self.assertEqual(self.decide("codex", "", rows=rows, tool=(tool, args | {"cc": "bo@example.invalid"})), "left_out")

    def test_claude_messages_typed_while_the_agent_works(self):
        stamp = (START + timedelta(minutes=9)).isoformat()
        rows = self.rows("claude", [("assistant", SHOWN), ("user", "What's left?")])
        queued = dict(type="attachment", timestamp=stamp, attachment=dict(
            type="queued_command", prompt="Send it", commandMode="prompt", rowSource="local"))
        self.assertIsNone(self.decide("claude", REPLY, rows=[*rows, queued]))
        approved = self.rows("claude", [("assistant", SHOWN), ("user", "Send it")])
        waiting = dict(type="queue-operation", operation="enqueue", timestamp=stamp, content="wait, stop")
        self.assertEqual(self.decide("claude", REPLY, rows=[*approved, waiting]), "withdrawn")
        self.assertIsNone(self.decide("claude", REPLY, rows=[*approved, waiting | {"content": "Also log my time"}]))
        self.assertIsNone(self.decide("claude", REPLY, rows=[
            *approved, waiting, dict(waiting, operation="remove")]))

    def test_claude_question_card_and_t3_message(self):
        stamp = START.isoformat()
        show = dict(type="assistant", timestamp=stamp, message={"content": [
            dict(type="tool_use", id="s", name="mcp__t3-code__send_to_user", input={"message": SHOWN})]})
        ask = dict(type="assistant", timestamp=stamp, message={"content": [
            dict(type="tool_use", id="q", name="AskUserQuestion", input={"questions": [{"question": "Send the reply to Ann?"}]})]})

        def answer(text):
            return dict(type="user", timestamp=stamp, toolUseResult={"answers": {"Due date?": "Friday", "Send the reply to Ann?": text}},
                        message={"content": [dict(type="tool_result", tool_use_id="q", content="x")]})

        self.assertIsNone(self.decide("claude", REPLY, rows=[show, ask, answer("Yes")]))
        self.assertIsNone(self.decide("claude", REPLY, rows=[show, ask, answer("Send it (Recommended)")]))
        self.assertEqual(self.decide("claude", REPLY, rows=[show, ask, answer("Not yet")]), "confirmation")

    def test_only_people_approve(self):
        approved = self.rows("claude", [("assistant", SHOWN), ("user", "Send it")])
        for change in ({"isMeta": True}, {"isSidechain": True}, {"isCompactSummary": True}, {"rowSource": "harness"},
                       {"origin": {"kind": "agent"}}, {"toolUseResult": {}}, {"entrypoint": "sdk-py"}):
            with self.subTest(change=change):
                self.assertEqual(self.decide("claude", REPLY, rows=[approved[0], approved[1] | change]), "context")
        self.expect("context", REPLY, ("assistant", SHOWN), ("user", "[T3 Code: message from another agent]\nSend it"))
        self.expect("context", REPLY, ("assistant", SHOWN), ("assistant", "Send it"))
        # A forwarded agent message doesn't cancel what the user said either.
        self.expect(None, REPLY, ("assistant", SHOWN), ("user", "Send it"), ("user", "[T3 Code: status]\nDone"))
        rows = self.rows("codex", [("assistant", SHOWN), ("user", "Send it")])
        rows[-1]["payload"]["internal_chat_message_metadata_passthrough"] = {"content_item_kinds": ["unknown"]}
        self.assertEqual(self.decide("codex", REPLY, rows=rows), "context")

    def test_unreadable_conversations(self):
        rows = self.rows("claude", [("assistant", SHOWN), ("user", "Send it")])
        self.assertEqual(self.decide("claude", REPLY, rows=rows, transcript_path="/nonexistent"), "context")
        self.assertEqual(self.decide("claude", REPLY, rows=rows, agent_id="child"), "delegated")
        rows = self.rows("codex", [("assistant", SHOWN), ("user", "Send it")])
        self.assertEqual(self.decide("codex", REPLY, rows=rows, session_id="other"), "context")
        self.assertIsNone(self.decide("codex", "git status", rows=[], session_id="other"))

    def test_trouble_reading_a_command_is_not_a_send(self):
        with patch("agent_hooks.policy.find", side_effect=RuntimeError):
            self.assertIsNone(self.decide("claude", "ls", []))
        self.assertEqual(decide("claude", None), "input")

    def wire(self, host, event, *flags):
        result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / "hook.py"), host, *flags],
                                input=json.dumps(event), capture_output=True, text=True, timeout=20, check=True)
        return json.loads(result.stdout)

    def test_wire_format(self):
        event = dict(hook_event_name="PreToolUse", tool_name="Bash", tool_input={"command": REPLY}, session_id="s")
        denied = self.wire("claude", event)["hookSpecificOutput"]
        self.assertEqual((denied["permissionDecision"], denied["hookEventName"]), ("deny", "PreToolUse"))
        self.assertNotIn("Ann", denied["permissionDecisionReason"])
        self.assertEqual(self.wire("codex", event | {"tool_input": {"command": "ls"}}), {})
        call = dict(hookEventName="PreToolUse", toolCall=dict(name="run_command", args={"CommandLine": REPLY}))
        self.assertEqual(self.wire("antigravity", call, "--dry-run")["decision"], "deny")
        self.assertIn("hookSpecificOutput", self.wire("claude", event, "--unknown"))

    def test_a_slow_check_only_stops_a_send(self):
        for output, denied in ((b"read\n", False), (b"read\nsend\n", True), (b"", True), (None, True)):
            expired = subprocess.TimeoutExpired("hook", 4, output=output)
            with patch.object(hook.subprocess, "run", side_effect=expired):
                self.assertEqual(bool(hook.run("claude")), denied, output)
        with patch.object(hook.subprocess, "run", side_effect=OSError):
            self.assertTrue(hook.run("claude"))


if __name__ == "__main__":
    unittest.main()
