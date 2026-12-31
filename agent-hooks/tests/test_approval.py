"""Wording the user really types, and wording that must never send an email."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from agent_hooks.approval import approves, retries, withdraws

SEND = (
    "Send it", "send it.", "Send it now", "send it!", "Send", "send now", "Send 1", "send #2", "Send D5", "send both",
    "Send both.", "send 1 and 2", "Send them", "send them all", "Send this", "send that one", "Send the email now",
    "Send the email", "send the draft", "Send the final version", "send draft 1", "Send your reply", "send the reply to Ann",
    "Send Ann the email", "Send it to Ann", "Resend it", "forward it to Dana", "Yes, send it", "yes send it please",
    "Ok send", "Looks good, send it", "Looks good. Send it.", "Perfect, please send it", "LGTM, send",
    "Go ahead and send it", "go ahead, send", "You can send it", "Can you send it?", "could you send it now?",
    "I approve you sending the email", "I approve sending this", "I approve, send it",
    "Send it, I approve you sending it since I can't do it from my phone right now",
    "I want you to send it", "I'm ok with you sending it", "Don't change anything. Send it", "Don't wait, send it",
    "Send 1, don't send 2", "“send both”", "\"send 1\"", "Yes, send this email to one@example.invalid, two@example.invalid.",
    "I can’t do it from my phone, so send it", "Send it to everyone on the thread", "Send it without the PDF",
)
DO_NOT_SEND = (
    "", "Looks good", "Yes", "ok", "Great, thanks", "I approve", "Let's send the Google Docs with public sharing",
    "remove the PDF and let's send the Google Docs with public sharing", "Send the PDF", "Share the doc with Ann",
    "Full send", "Full send this", "full send it", "$full-send", "Now full send that sprint", "/full-send",
    "<command-name>/full-send</command-name>", "Send me the draft", "send me it", "Send an email to Ann about Friday",
    "Draft a message I can send the team", "I'll send it myself", "I already sent it", "Did you send it?", "Should I send it?",
    "Send it?", "When will you send it?", "Why didn't you send it?", "Don't send it", "do not send it yet", "Never send it",
    "Let's not send it", "Wait, don't send it", "Send it. Wait, no", "Actually, send it to Bob instead", "Stop", "Hold on",
    "Send it once I approve", "Send it after I review the numbers", "Ann said \"send it\"", "> Send it\nWhat does this mean?",
    "Update the draft to remove the second paragraph", "Make it shorter before sending it", "For 1, remove the second paragraph",
    "The command to send it is wrong", "Tell me how you'd send it", "```\nsend it\n```",
)


class Approval(unittest.TestCase):
    def test_instructions_to_send(self):
        for text in SEND:
            with self.subTest(text=text):
                self.assertTrue(approves(text))

    def test_everything_else(self):
        for text in DO_NOT_SEND:
            with self.subTest(text=text):
                self.assertFalse(approves(text))

    def test_yes_needs_a_question_about_sending(self):
        for text in ("Yes", "yes please", "Ok", "Go ahead", "do it", "Approved."):
            with self.subTest(text=text):
                self.assertTrue(approves(text, "Here's the draft.\n\n**Should I send it?**"))
                self.assertFalse(approves(text, "Should I save this as a draft?"))
                self.assertFalse(approves(text, "I'll send it when you're ready. Is the date right?"))
        self.assertFalse(approves("Yes, but change the date", "Should I send it?"))
        self.assertTrue(approves("Should I send this reply to Ann?\nYes"))
        self.assertFalse(approves("Should I share this file with Ann?\nYes"))

    def test_asking_for_another_try(self):
        for text in ("Try again", "try again.", "Retry", "re-try", "Please try again", "Ok, try again now", "Can you try again?",
                     "Try once more", "try sending it again", "Try to send it again please", "Give it another try", "again"):
            with self.subTest(text=text):
                self.assertTrue(retries(text))
                self.assertFalse(approves(text))
        for text in ("", "ok", "Try again with a shorter intro", "Try again, make it shorter", "Try again. Wait, no", "Try?",
                     "Did you try again?", "Don't try again", "Try the staging link", "No, try again", "Actually, try again",
                     "Try another subject", "Ann said \"try again\"", "Try again tomorrow", "Try again after I review it"):
            with self.subTest(text=text):
                self.assertFalse(retries(text))

    def test_withdrawals(self):
        for text in ("wait", "Stop!", "Hold off", "don't send it", "Actually, one more change", "never mind"):
            self.assertTrue(withdraws(text), text)
        for text in ("Also log my time", "What's next?", "Send 2 as well", "Don't forget the Kernel task"):
            self.assertFalse(withdraws(text), text)


if __name__ == "__main__":
    unittest.main()
