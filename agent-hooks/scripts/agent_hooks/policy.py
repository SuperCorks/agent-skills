"""Shared policy. None means abstain and preserve all normal permission checks."""
from .detect import find
from .email_guard import Block, verify
from .hosts import adapt, history


def decide(host, event, *, offline=False, found=lambda: None):
    """Return a fixed denial code, or None to leave the host decision alone.

    `found` runs once a send is recognized. Until then every failure abstains.
    """
    try:
        call = adapt(host, event)
    except Exception:
        return "input"
    try:
        emails = find(call)
    except Exception:
        return None
    if not emails:
        return None
    found()
    if offline:
        return "dry_run"
    if call.event.get("agent_id"):
        return "delegated"
    try:
        conversation = history(call)
        for email in emails:
            verify(email, *conversation)
    except Block as block:
        return block.args[0]
    except Exception:
        return "context"
    return None
