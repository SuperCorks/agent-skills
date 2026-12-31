"""Private, append-only bug reports. JSON in on stdin for add, JSON out."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
from itertools import islice
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from urllib.parse import parse_qs, urlsplit

DATABASE = Path.home() / ".agents" / "state" / "log-bug" / "bugs.sqlite3"
TEXT = ("title", "project", "actual", "expected", "trigger", "context")
SCHEMA = """
CREATE TABLE IF NOT EXISTS bugs (
    id INTEGER PRIMARY KEY,
    logged_at TEXT NOT NULL,
    title TEXT NOT NULL, project TEXT, actual TEXT, expected TEXT,
    trigger TEXT, context TEXT, basis TEXT NOT NULL,
    sources TEXT NOT NULL, skills TEXT NOT NULL
)
"""
# Backstop for common accidental pastes. Summarize and redact before invoking.
SENSITIVE = re.compile(
    r"(?i)\b(?:bearer\s+\S+|(?:password|passwd|api[_ -]?key|token|secret|cookie)"
    r"\s*[:=]\s*\S+|(?:xox[baprs]-|gh[pousr]_|github_pat_|sk-)[\w-]{10,})"
    r"|-----BEGIN [\w ]*PRIVATE KEY-----"
)


def summary(value, limit):
    if (not isinstance(value, str) or not value.strip() or len(value) > limit
            or any(ord(c) < 32 for c in value)):
        raise ValueError(f"Expected a short, nonempty string (maximum {limit} characters).")
    if SENSITIVE.search(value):
        raise ValueError("Remove possible credentials before logging.")
    return " ".join(value.split())


def permalink(value):
    if not isinstance(value, str) or len(value) > 2048 or re.search(r"[\s\\]", value):
        raise ValueError("Expected a permalink.")
    try:
        url = urlsplit(value)
    except ValueError:
        raise ValueError("Invalid permalink.") from None
    if (url.scheme not in {"https", "http", "t3-thread", "t3cork", "t3cork-dev",
                           "t3cork-preview"} or not url.hostname or url.username is not None):
        raise ValueError("Use a web or T3 permalink without credentials.")
    # Slack replies are absent from channel history. Keep only the parent timestamp.
    query = ""
    if url.hostname.endswith(".slack.com"):
        parent = parse_qs(url.query).get("thread_ts", [""])[0]
        if re.fullmatch(r"[0-9]{10}\.[0-9]{6}", parent):
            query = "thread_ts=" + parent
    return summary(url._replace(query=query, fragment="").geturl(), 2048)


def read_report():
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        raise ValueError("Supply one JSON object on stdin.") from None
    if not isinstance(data, dict) or data.keys() - set(TEXT) - {"basis", "skills", "sources"}:
        raise ValueError("Expected a report with only supported fields.")
    if data.get("title") is None:
        raise ValueError("A short title is required.")
    report = {}
    for key in TEXT:
        text = data.get(key)
        if text is not None:
            text = summary(text, 200 if key in ("title", "project") else 1000)
            if "://" in text:
                raise ValueError("Put permalinks in sources instead of free text.")
        report[key] = text
    report["basis"] = data.get("basis", "reported")
    if report["basis"] not in ("reported", "observed"):
        raise ValueError("Use reported or observed for basis.")
    for key in ("sources", "skills"):
        values = data.get(key, [])
        if not isinstance(values, list):
            raise ValueError(f"{key} must be an array.")
        if key == "sources":
            items = [permalink(v) for v in values]
        else:
            items = [summary(v, 100).removeprefix("$") for v in values]
            if any(not re.fullmatch(r"[a-z0-9][a-z0-9._:-]*", v) for v in items):
                raise ValueError("Use skill names only in skills.")
        report[key] = json.dumps(list(dict.fromkeys(items)), ensure_ascii=False)
    return report


def open_log():
    directory = DATABASE.parent
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    if directory.is_symlink() or DATABASE.is_symlink():
        raise ValueError("The private log must not be a symlink.")
    directory.chmod(0o700)
    if DATABASE.exists():
        if not DATABASE.is_file() or DATABASE.stat().st_nlink != 1:
            raise ValueError("Expected a private regular database file.")
        DATABASE.chmod(0o600)
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    db.execute(SCHEMA)
    return db


def public_id(number):
    return f"BUG-{number:04d}"


def add(db, report):
    report["logged_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with db:
        row = db.execute(
            """INSERT INTO bugs
               (logged_at,title,project,actual,expected,trigger,context,basis,sources,skills)
               VALUES (:logged_at,:title,:project,:actual,:expected,:trigger,:context,
                       :basis,:sources,:skills)""", report)
    return {"id": public_id(row.lastrowid), "title": report["title"]}


def decode(row):
    item = dict(row)
    item["id"] = public_id(item["id"])
    for key in ("sources", "skills"):
        item[key] = json.loads(item[key])
    return item


def matches(db, project, query):
    # Literal, Unicode-aware substring search over the small local log.
    for row in db.execute("SELECT * FROM bugs ORDER BY id DESC"):
        if project and (row["project"] or "").casefold() != project.casefold():
            continue
        item = decode(row)
        if query and not any(query.casefold() in str(v).casefold()
                             for v in item.values() if v is not None):
            continue
        yield {key: item[key] for key in ("id", "logged_at", "project", "title")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("add", help="Read one report from stdin")
    commands.add_parser("show").add_argument("id")
    for action in ("list", "search"):
        sub = commands.add_parser(action)
        if action == "search":
            sub.add_argument("query")
        sub.add_argument("--project")
        sub.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()
    if not 1 <= getattr(args, "limit", 1) <= sys.maxsize:
        parser.error("Use a positive limit.")
    report = read_report() if args.command == "add" else None
    with closing(open_log()) as db:
        if args.command == "add":
            return add(db, report)
        if args.command == "show":
            key = args.id.upper().removeprefix("BUG-")
            if not re.fullmatch(r"[0-9]{1,18}", key):
                raise ValueError("Expected a bug ID such as BUG-0042.")
            row = db.execute("SELECT * FROM bugs WHERE id = ?", (int(key),)).fetchone()
            if row is None:
                raise ValueError("No such bug in this local log.")
            return decode(row)
        return list(islice(matches(db, args.project, getattr(args, "query", None)), args.limit))


if __name__ == "__main__":
    os.umask(0o077)
    try:
        print(json.dumps(main(), ensure_ascii=False))
    except (OSError, sqlite3.Error, ValueError) as error:
        sys.exit(f"log-bug: {error}")
