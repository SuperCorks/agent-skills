#!/usr/bin/env python3
"""Read T3 Code's local projections and resolve desktop thread deep links.

T3 keeps threads in `statev2.sqlite` (orchestration_v2_* tables) since mid-October 2026. Older stores
only have `state.sqlite` (projection_* tables). Both are read; a thread present in several databases of
one state directory is reported once, from the v2 store. statev2 also keeps a legacy `projection_threads`
table that stopped updating, so v2 databases are always read through their orchestration_v2_* tables.
"""

import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from urllib.parse import quote, unquote, urlsplit


SCHEMES = {"t3cork", "t3cork-dev", "t3cork-preview"}
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
# Sub-agent and delegated threads use provider-native IDs with %-escapes, up to a few hundred characters.
THREAD_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:%-]{0,511}\Z")


def parse_link(link):
    url = urlsplit(link)
    raw = [part.strip() for part in url.path.split("/") if part]
    parts = [unquote(part, errors="strict") for part in raw]
    if (
        url.scheme.lower() not in SCHEMES
        or url.netloc.lower() != "app"
        or len(parts) != 2
        or parts[0] == "new"
        or not IDENTIFIER.fullmatch(parts[0])
        or not THREAD_ID.fullmatch(parts[1])
    ):
        raise ValueError("expected t3cork://app/<environment-id>/<thread-id> (an existing thread)")
    # Provider-native thread IDs contain %-escapes themselves; keep the undecoded segment as a fallback.
    alternate = raw[1] if raw[1] != parts[1] and THREAD_ID.fullmatch(raw[1]) else None
    return parts[0], parts[1], alternate


def databases(args):
    if args.db:
        path = Path(args.db).expanduser().resolve()
        if not path.is_file():
            raise ValueError(f"database not found: {path}")
        return [path]
    if args.t3_home:
        bases = [Path(args.t3_home).expanduser()]
    else:
        bases = [Path.home() / ".t3", Path.home() / ".t3-fork"]
        if os.environ.get("T3CODE_HOME"):
            bases.insert(0, Path(os.environ["T3CODE_HOME"]).expanduser())
        # Implicit development runs may use a worktree-local .t3/dev store.
        bases.extend(parent / ".t3" for parent in [Path.cwd(), *Path.cwd().parents])
    paths = []
    for base in bases:
        for state_dir in (base / "userdata", base / "dev", base):
            for name in ("statev2.sqlite", "state.sqlite"):
                path = (state_dir / name).resolve()
                if path.is_file() and path not in paths:
                    paths.append(path)
    return paths


V2_THREADS = "orchestration_v2_projection_threads"
V2_MESSAGES = "orchestration_v2_projection_messages"
V2_TURN_ITEMS = "orchestration_v2_projection_turn_items"


def is_v2(db):
    return has_table(db, V2_THREADS)


def thread_rows(db, thread_id=None):
    """Yield thread rows (sub-agent children included) with the v1 column names, newest first."""
    if is_v2(db):
        clause, params = ("WHERE thread_id = ?", [thread_id]) if thread_id else ("", [])
        return db.execute(
            "SELECT thread_id, project_id, title, created_at, updated_at, archived_at, deleted_at, "
            "json_extract(payload_json, '$.lineage.relationshipToParent') AS relationship, "
            "json_extract(payload_json, '$.forkedFrom') AS forked_from, "
            f"json_extract(payload_json, '$.lineage.parentThreadId') AS parent_thread_id FROM {V2_THREADS} {clause} "
            "ORDER BY updated_at DESC, thread_id",
            params,
        )
    if not has_table(db, "projection_threads"):
        return iter(())
    if thread_id:
        return db.execute("SELECT *, NULL AS relationship FROM projection_threads WHERE thread_id=?", (thread_id,))
    return db.execute("SELECT *, NULL AS relationship FROM projection_threads ORDER BY updated_at DESC, thread_id")


def open_database(path):
    # Do not use immutable=1: an active T3 process may have messages in the WAL.
    db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("BEGIN")
    return db


def has_table(db, name):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None


def environment_id(path):
    file = path.parent / "environment-id"
    return file.read_text().strip() if file.is_file() else None


def thread_record(db, path, row):
    thread = dict(row)
    env = environment_id(path)
    record = {
        "source": "t3-code",
        "store": "sqlite_projection",
        "environment_id": env,
        "thread_id": thread["thread_id"],
        "session_id": thread["thread_id"],
        "title": thread["title"],
        "created_at": thread["created_at"],
        "updated_at": thread["updated_at"],
        "archived_at": thread.get("archived_at"),
        "deleted_at": thread.get("deleted_at"),
        "db": str(path),
    }
    if thread.get("relationship"):
        record["relationship_to_parent"] = thread["relationship"]
    if thread.get("relationship") == "fork":
        try:
            forked = json.loads(thread.get("forked_from") or "null") or {}
        except (ValueError, TypeError):
            forked = {}
        # Side-chat forks without a stable source run have forkedFrom = null but keep the lineage parent.
        record["fork_parent"] = forked.get("threadId") or thread.get("parent_thread_id")
    if env and IDENTIFIER.fullmatch(env) and THREAD_ID.fullmatch(thread["thread_id"]):
        record["deep_link"] = f"t3cork://app/{env}/{quote(thread['thread_id'], safe='')}"
    if has_table(db, "projection_projects") and thread.get("project_id"):
        project = db.execute("SELECT title, workspace_root FROM projection_projects WHERE project_id=?", (thread["project_id"],)).fetchone()
        if project:
            record.update(project_title=project["title"], cwd=project["workspace_root"])
    return record


def inventory(args):
    include_subagents = getattr(args, "include_subagents", False)
    seen = set()  # (state directory, thread id): databases() lists statev2 before state.sqlite
    for path in databases(args):
        try:
            with closing(open_database(path)) as db:
                # Read sub-agent rows too, so an older state.sqlite copy of a hidden child cannot reappear.
                for row in thread_rows(db):
                    key = (path.parent, row["thread_id"])
                    if key in seen:
                        continue
                    seen.add(key)
                    if row["relationship"] == "subagent" and not include_subagents:
                        continue
                    yield thread_record(db, path, row)
        except (OSError, sqlite3.Error) as error:
            print(f"could not read T3 database {path}: {error}", file=sys.stderr)


def find_thread(args):
    env, thread_id, alternate = parse_link(args.link) if args.link else (None, args.thread, None)
    if not thread_id or not THREAD_ID.fullmatch(thread_id):
        raise ValueError("provide --link or a valid --thread ID")
    matches = []
    checked = []
    for path in databases(args):
        checked.append(str(path))
        actual_env = environment_id(path)
        if env and env != actual_env:
            continue
        if any(found.parent == path.parent for found, _ in matches):
            continue  # this state directory's v2 store already has the thread
        with closing(open_database(path)) as db:
            row = next(iter(thread_rows(db, thread_id=thread_id)), None)
            if not row and alternate:
                row = next(iter(thread_rows(db, thread_id=alternate)), None)
            if row:
                matches.append((path, thread_record(db, path, row)))
    if not matches:
        detail = "; checked: " + ", ".join(checked) if checked else "; no local T3 databases found"
        target = f" in environment {env}" if env else ""
        raise ValueError(
            f"T3 thread {thread_id} not found{target}{detail}. "
            "Use --t3-home or --db for another store. A remote environment must be read on its host; "
            "the link's thread ID is not a native Codex/Claude session ID."
        )
    if len(matches) > 1:
        raise ValueError("multiple databases contain this thread; select one with --db: " + ", ".join(str(path) for path, _ in matches))
    return matches[0]


def v2_session_mapping(db, thread_id):
    if not has_table(db, "orchestration_v2_projection_provider_threads"):
        return {}
    row = db.execute(
        "SELECT provider, provider_instance_id, payload_json FROM orchestration_v2_projection_provider_threads "
        "WHERE thread_id=? ORDER BY last_run_ordinal DESC, updated_at DESC LIMIT 1",
        (thread_id,),
    ).fetchone()
    if not row:
        return {}
    try:
        payload = json.loads(row["payload_json"] or "{}")
    except (ValueError, TypeError):
        payload = {}
    native = (payload.get("nativeThreadRef") or {}) if isinstance(payload, dict) else {}
    return {
        "provider_name": native.get("driver") or payload.get("driver") or row["provider"],
        "provider_instance_id": row["provider_instance_id"],
        "native_session_id": native.get("nativeId"),
    }


def session_mapping(db, thread_id, path=None):
    if not is_v2(db):
        return v1_session_mapping(db, thread_id)
    mapping = v2_session_mapping(db, thread_id)
    if mapping.get("native_session_id"):
        return mapping
    # Threads migrated from the v1 store keep their session rows in v1 tables, in this file or in state.sqlite.
    legacy = v1_session_mapping(db, thread_id)
    sibling = path.with_name("state.sqlite") if path else None
    if not legacy.get("native_session_id") and sibling and sibling.is_file():
        try:
            with closing(open_database(sibling)) as old:
                legacy = v1_session_mapping(old, thread_id)
        except (OSError, sqlite3.Error):
            pass
    return legacy if legacy.get("native_session_id") else mapping


def v1_session_mapping(db, thread_id):
    mapping = {}
    session = {}
    if has_table(db, "projection_thread_sessions"):
        row = db.execute("SELECT * FROM projection_thread_sessions WHERE thread_id=?", (thread_id,)).fetchone()
        session = dict(row) if row else {}
        mapping = {key: session.get(key) for key in ("provider_name", "provider_instance_id")}
    cursor = {}
    if has_table(db, "provider_session_runtime"):
        row = db.execute("SELECT * FROM provider_session_runtime WHERE thread_id=?", (thread_id,)).fetchone()
        if row:
            runtime = dict(row)
            for key in ("provider_name", "provider_instance_id"):
                mapping[key] = runtime.get(key) or mapping.get(key)
            try:
                cursor = json.loads(runtime.get("resume_cursor_json") or "{}")
            except (ValueError, TypeError):
                pass
    provider = mapping.get("provider_name") or ""
    native_id = None
    if isinstance(cursor, dict):
        if provider.lower().startswith("claude"):
            native_id = cursor.get("resume")
        elif provider.lower() == "codex":
            native_id = cursor.get("threadId")
    mapping["native_session_id"] = native_id or session.get("provider_thread_id")
    return mapping


def message_source(db, thread_id, roles):
    """SQL and parameters for a thread's visible messages, one row shape for every store.

    Columns: role (the stored role), speaker (the label to print), text, attachments_json,
    attachments_hint (where attachment metadata lives), created_at, message_id.
    """
    placeholders = ",".join("?" for _ in roles)
    if not is_v2(db):
        return (
            "SELECT role, role AS speaker, text, attachments_json, "
            "'projection_thread_messages.attachments_json' AS attachments_hint, created_at, message_id "
            f"FROM projection_thread_messages WHERE thread_id=? AND role IN ({placeholders})",
            [thread_id, *roles],
        )
    parts = [(
        # A user-role row created by an agent or a schedule is not the user speaking: label it.
        "SELECT role, CASE WHEN role = 'user' AND coalesce(json_extract(payload_json, '$.createdBy'), 'user') <> 'user' "
        "THEN 'user (sent by ' || json_extract(payload_json, '$.createdBy') || ')' ELSE role END AS speaker, "
        "coalesce(json_extract(payload_json, '$.text'), '') AS text, "
        "json_extract(payload_json, '$.attachments') AS attachments_json, "
        f"'{V2_MESSAGES}.payload_json' AS attachments_hint, created_at, message_id "
        f"FROM {V2_MESSAGES} WHERE thread_id=? AND streaming=0 AND role IN ({placeholders})",
        [thread_id, *roles],
    )]
    if has_table(db, "orchestration_v2_legacy_imports") and has_table(db, "projection_thread_messages") and db.execute(
        "SELECT 1 FROM orchestration_v2_legacy_imports WHERE thread_id=?", (thread_id,)
    ).fetchone():
        # Threads imported from v1 keep reasoning, and anything not yet imported, only in the v1 table.
        parts.append((
            "SELECT role, role, text, attachments_json, 'projection_thread_messages.attachments_json', created_at, message_id "
            f"FROM projection_thread_messages WHERE thread_id=? AND role IN ({placeholders}) "
            f"AND message_id NOT IN (SELECT message_id FROM {V2_MESSAGES} WHERE thread_id=?)",
            [thread_id, *roles, thread_id],
        ))
    if "reasoning" in roles and has_table(db, V2_TURN_ITEMS):
        # v2 keeps reasoning as turn items, not messages.
        parts.append((
            "SELECT 'reasoning', 'reasoning', coalesce(json_extract(payload_json, '$.text'), ''), NULL, NULL, "
            "coalesce(json_extract(payload_json, '$.startedAt'), updated_at), turn_item_id "
            f"FROM {V2_TURN_ITEMS} WHERE thread_id=? AND type='reasoning'",
            [thread_id],
        ))
    sql = "SELECT * FROM (" + " UNION ALL ".join(part for part, _ in parts) + ")"
    return sql, [param for _, params in parts for param in params]


def resolve(args):
    path, record = find_thread(args)
    with closing(open_database(path)) as db:
        record.update(session_mapping(db, record["thread_id"], path))
        source, params = message_source(db, record["thread_id"], ("user", "assistant", "reasoning"))
        counts = {row["role"]: row["count"] for row in db.execute(
            f"SELECT role, COUNT(*) AS count FROM ({source}) GROUP BY role", params,
        )}
        record.update(message_count=sum(counts.values()), message_counts_by_role=counts)
    print(json.dumps(record, ensure_ascii=False))


def show(args):
    path, record = find_thread(args)
    roles = ("user", "assistant", "reasoning") if args.include_reasoning else ("user", "assistant")
    with closing(open_database(path)) as db:
        source, params = message_source(db, record["thread_id"], roles)
        if args.limit:
            # Read only the newest rows, then restore chronological order.
            rows = list(db.execute(f"{source} ORDER BY created_at DESC, message_id DESC LIMIT ?", (*params, args.limit)))[::-1]
        else:
            rows = list(db.execute(f"{source} ORDER BY created_at, message_id", params))
    link = record.get("deep_link") or ("(no deep link for this thread id)" if record.get("environment_id") else "(environment-id unavailable)")
    print(f"Thread: {record['title']}\nLink: {link}\nDatabase: {path}")
    parent = record.get("fork_parent")
    if parent:
        print(f"Forked from thread {parent}; messages from before the fork are in that thread (show --thread {parent}).")
    print()
    for message in rows:
        text = message["text"]
        attachments = message["attachments_json"]
        if attachments and attachments != "[]":
            text += f"\n[attachments; metadata in {message['attachments_hint']}]"
        print(f"{message['speaker']}: {text}\n")


def positive_int(raw):
    number = int(raw)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("inventory", "subjects", "resolve", "show"):
        sub = commands.add_parser(command)
        stores = sub.add_mutually_exclusive_group()
        stores.add_argument("--db", help="explicit statev2.sqlite or state.sqlite path")
        stores.add_argument("--t3-home", help="T3 base directory (userdata/dev discovered beneath it)")
        if command in ("resolve", "show"):
            targets = sub.add_mutually_exclusive_group(required=True)
            targets.add_argument("--link", help="t3cork://app/<environment-id>/<thread-id>")
            targets.add_argument("--thread", help="T3 thread ID, for an explicitly selected or local store")
        if command in ("inventory", "subjects"):
            sub.add_argument("--include-subagents", action="store_true", help="also list T3 sub-agent child threads (v2 stores)")
        if command in ("subjects", "show"):
            sub.add_argument("--limit", type=positive_int, default=5 if command == "subjects" else None)
        if command == "show":
            sub.add_argument("--include-reasoning", action="store_true", help="include separately stored reasoning messages")
    args = parser.parse_args()
    try:
        if args.command == "inventory":
            for record in inventory(args):
                print(json.dumps(record, ensure_ascii=False))
        elif args.command == "subjects":
            records = sorted((row for row in inventory(args) if not row["deleted_at"]), key=lambda row: row["updated_at"], reverse=True)
            print("## T3 Code")
            for record in records[:args.limit]:
                print(f"- {record['title']} ({record['updated_at']}, {record.get('deep_link', record['thread_id'])})")
            print()
        elif args.command == "resolve":
            resolve(args)
        else:
            show(args)
    except (ValueError, OSError, sqlite3.Error) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
