"""Host wire formats and readers for local JSONL transcripts."""
from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path
import re
import stat


def require(condition):
    if not condition:
        raise ValueError("missing or ambiguous evidence")


def decode(data):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs))
        return obj

    return json.loads(data, object_pairs_hook=unique, parse_constant=lambda _: require(False))


@dataclass(frozen=True)
class Call:
    host: str
    name: str
    args: dict
    cwd: str
    event: dict


def call_args(name, args):
    if isinstance(args, str):
        args = {"code": args} if name in ("exec", "functions.exec", "apply_patch") else decode(args)
    return args


def adapt(host, event):
    if host == "antigravity":
        require(event["hookEventName"] == "PreToolUse")
        tool = event["toolCall"]
        name, args = tool["name"], tool["args"]
        if name == "call_mcp_tool":
            require(isinstance(args["ServerName"], str) and isinstance(args["ToolName"], str))
            name = "mcp__" + args["ServerName"] + "__" + args["ToolName"]
            args = args["Arguments"]
            if isinstance(args, str):
                args = decode(args)
    else:
        require(host in ("codex", "claude") and event["hook_event_name"] == "PreToolUse")
        name = event["tool_name"]
        args = call_args(name, event["tool_input"])
    require(isinstance(name, str) and name.strip() and isinstance(args, dict))
    return Call(host, name, args, event.get("cwd", ""), event)


@dataclass(frozen=True)
class Said:
    """Text visible to the user. `question` is what a user's answer replied to."""
    role: str
    text: str
    time: float
    question: str = ""


@dataclass(frozen=True)
class Ran:
    """A tool call that finished without an error."""
    call: Call


# Agents, schedulers and hosts also write into the user's side of a conversation.
NOT_HUMAN = ("[T3 Code:", "<task-notification>", "<system-reminder>", "<local-command", "[Request interrupted")


def when(stamp):
    time = datetime.fromisoformat(stamp)
    require(time.tzinfo is not None)
    return time.timestamp()


def plain(content):
    if isinstance(content, str):
        return content
    return "\n".join(p["text"] for p in content if isinstance(p, dict) and isinstance(p.get("text"), str)
                     and p.get("type") in ("text", "input_text", "output_text"))


def shown_by_tool(name, args):
    """Messages and questions an agent shows through a tool instead of its reply."""
    if name.endswith("send_to_user") and isinstance(args.get("message"), str):
        return args["message"]
    if name == "AskUserQuestion":
        return "\n".join(
            "\n".join([q.get("question", ""), *(f"{o.get('label', '')}\n{o.get('description', '')}\n{o.get('preview', '')}"
                                                for o in q.get("options", []))])
            for q in args.get("questions", []))
    return ""


def claude(rows, call):
    items, calls, queue = [], {}, []
    for row in rows:
        kind = row.get("type")
        if kind == "queue-operation":
            # A message typed while the agent works waits here until it is delivered.
            text = row.get("content")
            if row.get("operation") == "enqueue" and isinstance(text, str):
                queue.append((text, when(row["timestamp"])))
            elif row.get("operation") == "dequeue" and queue:
                queue.pop(0)
            elif row.get("operation") == "remove":
                queue = [q for q in queue if q[0] != text]
            continue
        if row.get("isSidechain") or row.get("isMeta") or row.get("isCompactSummary"):
            continue
        if kind == "attachment":
            queued = row.get("attachment", {})
            if (queued.get("type") == "queued_command" and queued.get("commandMode") == "prompt"
                    and queued.get("rowSource") == "local"):
                items.append(Said("user", plain(queued["prompt"]), when(row["timestamp"])))
            continue
        if kind not in ("user", "assistant"):
            continue
        content, time = row["message"]["content"], when(row["timestamp"])
        parts = [{"type": "text", "text": content}] if isinstance(content, str) else content
        if kind == "assistant":
            text = plain(parts)
            if text:
                items.append(Said("assistant", text, time))
            for part in parts:
                if part.get("type") == "tool_use":
                    calls[part["id"]] = (part["name"], part["input"])
                    shown = shown_by_tool(part["name"], part["input"])
                    if shown:
                        items.append(Said("assistant", shown, time))
            continue
        results = [p for p in parts if p.get("type") == "tool_result"]
        for part in results:
            name, args = calls.get(part.get("tool_use_id"), ("", {}))
            answers = row.get("toolUseResult")
            if name == "AskUserQuestion" and isinstance(answers, dict) and isinstance(answers.get("answers"), dict):
                items.append([Said("user", str(a), time, q) for q, a in answers["answers"].items()])
            elif name and not part.get("is_error"):
                items.append(Ran(Call("claude", name, args, row.get("cwd") or call.cwd, {})))
        if results or "toolUseResult" in row or "sourceToolAssistantUUID" in row:
            continue
        typed = row.get("origin", {}).get("kind") == "human" or (
            # T3 passes on what the user typed through the SDK.
            "origin" not in row and row.get("entrypoint") == "t3-code" and row.get("rowSource") == "local"
            and row.get("promptSource") == "sdk" and row.get("userType") == "external")
        if typed:
            items.append(Said("user", plain(parts), time))
    return items, queue


FAILED = re.compile(r"Script failed|Script error|blocked by PreToolUse|exit(?:ed with)?[ _]code[\\\"':\s]*[1-9]", re.I)


def codex(rows, call):
    require(rows and rows[0].get("type") == "session_meta" and rows[0]["payload"]["id"] == call.event["session_id"])
    items, calls = [], {}
    for row in rows:
        if row.get("type") != "response_item":
            continue
        item = row["payload"]
        kind, time = item.get("type"), when(row["timestamp"])
        if kind == "message" and item["role"] == "assistant":
            items.append(Said("assistant", plain(item["content"]), time))
        elif kind == "message" and item["role"] == "user":
            meta = item.get("internal_chat_message_metadata_passthrough") or {}
            typed = [part for part, label in zip(item["content"], meta.get("content_item_kinds", []))
                     if label == "user.text"]
            if typed:
                items.append(Said("user", plain(typed), time))
        elif kind in ("function_call", "custom_tool_call"):
            name, args = item.get("name") or "", item.get("arguments") or item.get("input") or ""
            try:
                args = call_args(name, args)
            except ValueError:
                args = {}
            calls[item.get("call_id")] = (name, args)
            shown = shown_by_tool(name, args)
            if not shown and "send_to_user" in str(args.get("code", "")):
                shown = args["code"].replace("\\n", "\n").replace('\\"', '"').replace("\\'", "'")
            if shown:
                items.append(Said("assistant", shown, time))
        elif kind in ("function_call_output", "custom_tool_call_output"):
            name, args = calls.get(item.get("call_id"), ("", {}))
            if name and not FAILED.search(json.dumps(item.get("output"))[:4000]):
                items.append(Ran(Call("codex", name, args, call.cwd, {})))
    return items, []


def antigravity(rows, call):
    items = []
    for row in rows:
        if row.get("status") != "DONE" or not row.get("created_at"):
            continue
        time = when(row["created_at"])
        if row.get("type") == "USER_INPUT" and row.get("source") == "USER_EXPLICIT":
            text, end, _ = row["content"].removeprefix("<USER_REQUEST>\n").partition("\n</USER_REQUEST>")
            require(end)
            items.append(Said("user", text, time))
        elif row.get("type") == "PLANNER_RESPONSE" and row.get("source") == "MODEL" and row.get("content"):
            items.append(Said("assistant", row["content"], time))
    return items, []


TAIL = 32 * 1024 * 1024


def read_rows(path, first=False):
    require(path.is_absolute() and stat.S_ISREG(path.lstat().st_mode))
    with path.open("rb") as stream:
        head = [json.loads(stream.readline(2**20))] if first else []
        size = stream.seek(0, 2)
        stream.seek(max(0, size - TAIL))
        lines = stream.read().splitlines()
    rows = []
    for line in lines[1:] if size > TAIL else lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue  # The host may still be writing the last line.
        if isinstance(row, dict):
            rows.append(row)
    return head + rows if size > TAIL else rows


def history(call):
    """The conversation, oldest first, and any typed messages not yet delivered.

    A question card with several answers is a list of Said, one per question.
    """
    event = call.event
    if call.host == "antigravity":
        session = event["conversationId"]
        require(session and session == event["rootConversationId"])
        path = Path(event["transcriptPath"]).expanduser()
        require(path.parts[-5:] == ("brain", session, ".system_generated", "logs", "transcript_full.jsonl"))
        items, queue = antigravity(read_rows(path), call)
    else:
        rows = read_rows(Path(event["transcript_path"]).expanduser(), first=call.host == "codex")
        items, queue = (claude if call.host == "claude" else codex)(rows, call)

    def human(item):
        return not (isinstance(item, Said) and item.role == "user" and (
            not item.text.strip() or item.text.lstrip().startswith(NOT_HUMAN)))

    return list(filter(human, items)), [q for q in queue if not q[0].lstrip().startswith(NOT_HUMAN)]
