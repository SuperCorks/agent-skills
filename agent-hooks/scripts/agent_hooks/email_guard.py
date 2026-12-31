"""Check that the user saw this email and then said to send it."""
import html
from pathlib import Path
import re
import unicodedata

from .approval import approves, retries, withdraws
from .detect import OPAQUE, finished
from .hosts import Ran, Said


class Block(Exception):
    """Internal reason identifier. Never carry command, transcript or exception text."""


def block_unless(condition, reason):
    if not condition:
        raise Block(reason)


SAME = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-"})


def normal(text):
    """Compare wording, not Markdown, quote marks, line wrapping or curly quotes."""
    text = unicodedata.normalize("NFKC", text).translate(SAME)
    text = re.sub(r"(?m)^[ \t]*(?:>[ \t]?)+", "", text)
    text = re.sub(r"[*_`#\\]", "", text)
    return " ".join("".join(c for c in text if c.isspace() or not unicodedata.category(c).startswith("C")).split())


def from_html(body):
    body = re.sub(r"(?i)<(?:br|/p|/div|/li|/h\d)\b[^>]*>", "\n", body)
    return html.unescape(re.sub(r"<[^>]+>", "", body))


def links(body):
    return [html.unescape(link) for link in re.findall(r"""(?i)\bhref\s*=\s*["']([^"']+)""", body)]


def revises(text, body):
    """Whether `text` shows another version of this email rather than a mention of it."""
    def runs(value):
        words = value.split()
        return {tuple(words[i:i + 3]) for i in range(max(1, len(words) - 2))}

    text, body = text.lower(), body.lower()
    shared = len(runs(body) & runs(text)) / len(runs(body))
    words = body.split()
    whole = " ".join(words[:2]) in text and words[-1] in text.split()
    return shared >= 0.5 or whole and shared >= 0.25


ADDRESS = re.compile(r"[\w.+'-]+@[\w-]+(?:\.[\w-]+)+")
CC = re.compile(r"(?i)^[\s>*_|-]*cc\b[\s*_|]*(?::|\|)")
BULLET = re.compile(r"^[\s>]*[-*\u2022]\s")
LEAVES_OUT = re.compile(r"(?i)\b(?:drop|remove|without|except|skip|exclude|leave|take|only)\b")


def cc_lists(text):
    """The addresses on each Cc line, including bullets written below it."""
    found, current = [], None
    for line in text.splitlines():
        if CC.match(line):
            current = set()
            found.append(current)
        elif not BULLET.match(line):
            current = None
        if current is not None:
            current.update(a.lower() for a in ADDRESS.findall(line))
    return [people for people in found if people]


def verify(email, items, queue):
    """Raise Block unless the latest human message approves this exact email."""
    block_unless(email != OPAQUE and (email.body.strip() or email.action == "forward"), "unreadable")
    block_unless(not any(withdraws(text) for text, _ in queue), "withdrawn")

    # The latest thing the user said decides. A question card holds several answers.
    human = [i for i, item in enumerate(items)
             if isinstance(item, list) or isinstance(item, Said) and item.role == "user"]
    block_unless(human, "context")
    latest = human[-1]
    # "Try again" keeps the approval it follows.
    while len(human) > 1 and isinstance(items[human[-1]], Said) and retries(items[human[-1]].text):
        human.pop()
    last = human[-1]
    said = items[last] if isinstance(items[last], list) else [items[last]]
    before = [i for i in items[:last] if isinstance(i, Said)]
    offer = next((i.text for i in reversed(before) if i.role == "assistant"), "")
    block_unless(any(approves(s.text, s.question or offer) for s in said), "confirmation")
    approved_at = said[0].time

    # What the user could have seen, including text they wrote themselves.
    shown = [(i.role, normal(i.text)) for i in before + said]
    body = normal(from_html(email.body) if email.html else email.body)
    if body:
        match = next((i for i in reversed(range(len(shown))) if body in shown[i][1]), None)
        block_unless(match is not None, "changed")
        block_unless(not any(role == "assistant" and revises(text, body)
                             for role, text in shown[match + 1:]), "superseded")
        since = [normal(i.text) for i in items[last + 1:latest] if isinstance(i, Said) and i.role == "assistant"]
        block_unless(not any(body not in text and revises(text, body) for text in since), "superseded")
        first = next(i for i, (_, text) in enumerate(shown) if body in text or revises(text, body))
    else:
        first = max((i for i, (role, _) in enumerate(shown) if role == "assistant"), default=0)
    # Details count from the first version of this email on, not from the whole session.
    everything = "\n".join(text for _, text in shown[first:]).lower()
    block_unless(all(normal(link).lower() in everything for link in links(email.body) if email.html), "changed")
    if email.action == "send":
        subject = normal(re.sub(r"(?i)^(?:re|fwd?):\s*", "", email.subject)).lower()
        block_unless(subject and subject in everything, "changed")

    block_unless(all(normal(a) in everything for a in email.to + email.cc + email.bcc), "recipients")
    block_unless(email.action not in ("send", "forward") or email.to, "recipients")
    if email.action == "reply-all":
        block_unless(re.search(r"repl\w*[ -]+(?:to[ -]+)?(?:all|everyone)", everything), "recipients")
        # gws can miss the original Cc list, so people the user saw there must be in the command.
        # Another mail tool only needs them when it's given a list of its own.
        texts = [i.text for i in before + said]
        listed = next(((n, people) for n in reversed(range(len(texts)))
                       if body in shown[n][1] and (people := cc_lists(texts[n]))), None)
        if (email.cc or email.gws) and listed:
            n, people = listed
            edited = any(role == "user" and LEAVES_OUT.search(text) for role, text in shown[n + 1:])
            block_unless(edited or any(p <= {*email.to, *email.cc, *email.bcc} for p in people), "left_out")
    for name in email.files:
        path = Path(name)
        block_unless(path.is_file() and normal(path.name).lower() in everything
                     and path.stat().st_mtime <= approved_at, "attachments")

    for item in items[last + 1:]:
        block_unless(not (isinstance(item, Ran) and email in finished(item.call)), "sent")
