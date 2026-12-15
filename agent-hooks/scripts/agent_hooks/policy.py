"""Shared policy. True means abstain and preserve all normal permission checks."""
from hashlib import sha256
import os
from pathlib import Path
import stat

from . import jev
from .detect import Scan, operation
from .intent import Block
from .email_guard import email
from .hosts import adapt, recent, require


def consume(directory, host, human):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    status = directory.lstat()
    require(stat.S_ISDIR(status.st_mode) and status.st_uid == os.getuid() and not status.st_mode & 0o077)
    # Do not include tool-call ID or send arguments. Retries cannot change the key.
    key = sha256((host + "\0" + human.identity).encode()).hexdigest()
    try:
        fd = os.open(directory / key, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise Block("replay") from None
    os.close(fd)


def decide(host, event, *, offline=False, transport=jev.post, ledger=None):
    """Return a fixed denial code, or None to leave the host decision alone."""
    stage = "input"
    try:
        call = adapt(host, event)
        scan = Scan()
        candidate = operation(call, scan)
        if candidate is None:
            scan.classify(call, transport, offline)
            return None
        if offline:
            return "dry_run"
        stage = "draft"
        draft = email(*candidate)
        stage = "context"
        review, human = recent(call)
        if review.text != draft.review():
            return "changed"
        stage = "confirmation"
        evidence = draft.evidence(human.text)
        stage = "authorization_service"
        if not jev.authorized(evidence, transport):
            return "authorization"
        # Recheck the local evidence after waiting for the network.
        stage = "changed"
        require((review, human) == recent(call) and draft == email(*candidate))
        stage = "ledger"
        consume(ledger or Path.home() / ".agent-hooks" / "email-guard", host, human)
        return None
    except Block as block:
        return block.args[0]
    except Exception:
        return stage


def check(host, event, **options):
    return decide(host, event, **options) is None
