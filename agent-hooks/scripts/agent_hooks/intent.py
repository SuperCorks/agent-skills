"""Bounded intent classification. Only fixed labels can cross the network."""
from dataclasses import dataclass, field
import re

from . import jev
from .hosts import intent_messages


class Block(Exception):
    """Internal reason identifier. Never carry command, transcript or exception text."""


WORDS = {
    "no_send": r"do not send|don't send|don’t send|never send|without sending|skip(?= email)",
    "read": r"read|list|search|fetch|get|review|inspect|check|status|audit|lookup|query",
    "tasks": r"tasks?|issues?|projects?|tickets?|tracks?",
    "edit": r"edit|change|update|fix|write|create|prepare|remove|replace",
    "test": r"tests?|testing|pytest|unittest|build|compile|lint|verify|dry[- ]run|simulate",
    "draft": r"drafts?|compose|preview",
    "email": r"e-?mails?|gmail|mails?|mailer|mailbox|smtp(?:lib)?|nodemailer|outbox|inbox",
    "recipient": r"recipients?|bcc|cc|addressees?",
    "attachment": r"attachments?|attach|pdf",
    "share": r"share|sharing|permissions?|documents?|docs?",
    "send": r"send|sending|deliver|delivery|dispatch|forward|reply|resend",
    "notify": r"notify|notifications?|reminder|outreach",
    "network": r"curl|requests|http|fetch|post|api",
    "script": r"python[\d.]*|node|py|[cm]?js|sh|bash|zsh|ruby|perl",
}
PATTERN = re.compile(r"\b(?:" + "|".join(f"(?P<{k}>{v})" for k, v in WORDS.items()) + r")\b", re.I)
MAIL = {"email", "recipient", "draft"}
ACTION = {"send", "notify"}


def labels(text):
    if text.startswith("Final email for review"):
        return ["email", "draft", "review"]
    text = re.sub(r"(?<!\S)\S+@\S+|https?://\S+", " ", text[:8192])
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text).replace("_", " ")
    return list(dict.fromkeys(m.lastgroup for m in PATTERN.finditer(text)))


@dataclass
class Evidence:
    signals: list = field(default_factory=list)
    incomplete: bool = False
    send_flag: bool = False

    def observe(self, text):
        self.signals = list(dict.fromkeys(self.signals + labels(text)))

    def classify(self, call, transport, offline):
        signals = set(self.signals)
        # An explicit send flag on an opaque mail command is concrete evidence.
        if self.incomplete and self.send_flag and "email" in signals:
            raise Block("opaque")
        # A conversation about mail cannot turn a generic API write into a send.
        if not signals & ACTION:
            return
        try:
            messages = [{"role": role, "actions": labels(text) or ["other"]}
                        for role, text in intent_messages(call)]
        except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError):
            return
        if not any("email" in message["actions"] for message in messages):
            return
        if offline or (self.incomplete and "send" in signals and signals & MAIL):
            raise Block("opaque")
        state = {"messages": messages,
                 "operation": {"actions": self.signals, "inspection_incomplete": self.incomplete}}
        try:
            likely_send = jev.sending(state, transport)
        except Exception:
            raise Block("intent_service") from None
        if likely_send:
            raise Block("intent")
