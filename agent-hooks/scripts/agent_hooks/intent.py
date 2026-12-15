"""Bounded intent classification. Only fixed labels can cross the network."""
from dataclasses import dataclass, field
import re

from . import jev
from .hosts import intent_messages


class Block(Exception):
    """Internal reason identifier. Never carry command, transcript or exception text."""


WORDS = {
    "no_send": r"do not send|don't send|don’t send|never send|without sending|skip email",
    "read": r"read|list|search|fetch|get|review|inspect|check|status|audit|lookup|query",
    "tasks": r"tasks?|issues?|projects?|tickets?|tracks?",
    "edit": r"edit|change|update|fix|write|create|prepare|remove|replace",
    "test": r"tests?|testing|pytest|unittest|build|compile|lint|verify|dry[- ]run|simulate",
    "draft": r"drafts?|compose|preview",
    "email": r"e-?mails?|gmail|mail|mailer|mailbox|smtp(?:lib)?|nodemailer|outbox|inbox",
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
    executable: bool = False

    def observe(self, text):
        self.signals = list(dict.fromkeys(self.signals + labels(text)))

    def classify(self, call, transport, offline):
        signals = set(self.signals)
        if not (self.incomplete or self.executable or signals & ACTION):
            return
        if signals & MAIL and "send" in signals and self.incomplete:
            raise Block("opaque")
        try:
            messages = [{"role": role, "actions": labels(text) or ["other"]}
                        for role, text in intent_messages(call)]
        except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError):
            messages = []
        context = {tag for message in messages for tag in message["actions"]}
        # A library import or a draft read by itself is not a delivery clue.
        if not (signals & ACTION or (self.incomplete and signals & MAIL)
                or (context & MAIL and context & ACTION)):
            return
        suspected = bool(signals & MAIL or (signals & ACTION and context & MAIL))
        if offline or not messages:
            if suspected and (self.incomplete or signals & ACTION):
                raise Block("opaque")
            return
        state = {"messages": messages,
                 "operation": {"actions": self.signals, "inspection_incomplete": self.incomplete}}
        try:
            likely_send = jev.sending(state, transport)
        except Exception:
            if suspected:
                raise Block("intent_service") from None
            return
        if likely_send:
            raise Block("intent")
