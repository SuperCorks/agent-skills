"""Shared policy. True means abstain and preserve all normal permission checks."""
from hashlib import sha256
import os
from pathlib import Path
import stat

from . import jev
from .detect import operation
from .email_guard import email
from .hosts import adapt, recent, require


def consume(directory, host, human):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    status = directory.lstat()
    require(stat.S_ISDIR(status.st_mode) and status.st_uid == os.getuid() and not status.st_mode & 0o077)
    # Do not include tool-call ID or send arguments. Retries cannot change the key.
    key = sha256((host + "\0" + human.identity).encode()).hexdigest()
    fd = os.open(directory / key, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)


def check(host, event, *, offline=False, transport=jev.post, ledger=None):
    try:
        call = adapt(host, event)
        candidate = operation(call)
        if candidate is None:
            return True
        if offline:
            return False
        draft = email(*candidate)
        review, human = recent(call)
        require(review.text == draft.review())
        require(jev.authorized(draft.evidence(human.text), transport))
        # Recheck the local evidence after waiting for the network.
        require((review, human) == recent(call) and draft == email(*candidate))
        consume(ledger or Path.home() / ".agent-hooks" / "email-guard", host, human)
        return True
    except Exception:
        return False
