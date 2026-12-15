"""Host wire formats and conservative readers for local JSONL transcripts."""
from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path
import stat
import time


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
        name, args = event["tool_name"], event["tool_input"]
        if isinstance(args, str) and name not in ("exec", "functions.exec", "apply_patch"):
            args = decode(args)
        elif isinstance(args, str):
            args = {"code": args}
    require(isinstance(name, str) and name.strip() and isinstance(args, dict))
    return Call(host, name, args, event.get("cwd", ""), event)


@dataclass(frozen=True)
class Message:
    role: str
    text: str
    identity: str
    timestamp: float


@dataclass(frozen=True)
class PromptEcho:
    text: str


def message(role, text, identity, row):
    require(role in ("user", "assistant"))
    require(isinstance(text, str) and text and isinstance(identity, str) and identity)
    stamp = datetime.fromisoformat(row["timestamp"])
    require(stamp.tzinfo is not None)
    return Message(role, text, identity, stamp.timestamp())


def codex(row, event):
    kind = row["type"]
    if kind == "event_msg":
        require(row["payload"]["type"] in {"token_count", "item_completed", "task_started",
                                           "task_complete", "thread_settings_applied"})
        if row["payload"]["type"] == "item_completed":
            item = row["payload"]["item"]
            if item["type"] == "UserMessage":
                require(row["payload"]["turn_id"] == event["turn_id"])
                part, = item["content"]
                return PromptEcho(part["text"])
            require(item["type"] == "Reasoning")
        return
    if kind in ("turn_context", "token_usage_record", "world_state", "configuration_update"):
        return
    require(kind == "response_item")
    item = row["payload"]
    if item["type"] in ("function_call", "custom_tool_call"):
        require(item["call_id"] and item["call_id"] == event["tool_use_id"])
        return
    if item["type"] == "reasoning":
        return
    require(item["type"] == "message")
    role = item["role"]
    if role == "developer":
        return
    part, = item["content"]
    if role == "user":
        meta = item["internal_chat_message_metadata_passthrough"]
        require(meta["content_item_kinds"] == ["user.text"])
        require(meta["content_item_metadata"][0]["provenance"]["type"] == "user")
        require(meta["turn_id"] and meta["turn_id"] == event["turn_id"])
        require(part["type"] == "input_text")
    else:
        require(item.get("phase") == "final_answer" and part["type"] == "output_text")
    return message(role, part["text"], item["id"], row)


def t3_prompt(row, event, content):
    # T3 forwards both human prompts and agent messages through the SDK.
    # Never strip a forwarding header to recover an apparent confirmation.
    prompt = event.get("prompt_id")
    return (
        "origin" not in row
        and row.get("entrypoint") == "t3-code"
        and row.get("rowSource") == "local"
        and row.get("promptSource") == row.get("turnOrigin") == "sdk"
        and row.get("userType") == "external"
        and row.get("isSidechain") is False
        and isinstance(prompt, str) and bool(prompt)
        and row.get("promptId") == row.get("turnPromptId") == prompt
        and isinstance(content, str)
        and not content.lstrip().startswith("[T3 Code:")
    )


def claude(row, event, after_confirmation=False):
    if row["type"] == "last-prompt":
        require(row["sessionId"] == event["session_id"])
        return PromptEcho(row["lastPrompt"])
    if row["type"] in ("ai-title", "file-history-snapshot", "mode"):
        return
    require(row["sessionId"] == event["session_id"] and not row.get("isSidechain"))
    if row["type"] in ("api-request", "api-request-route", "tools-used", "atis-latch", "cost-state"):
        return
    if row["type"] in ("data-flow-records", "data-flow-incomplete", "derived-from",
                       "custom-title", "session-owner", "agent-name", "pr-link"):
        return
    if row["type"] == "system" and row.get("subtype") == "stop_hook_summary":
        return
    if row["type"] == "attachment" and row["attachment"]["type"] in ("prompt_snapshot", "hook_success"):
        return
    if row["type"] == "queue-operation":
        # Reading backwards, never skip a pending prompt newer than the confirmation.
        require(after_confirmation and row["operation"] in ("enqueue", "dequeue"))
        return
    role = row["type"]
    require(row["message"]["role"] == role and not row.get("isMeta"))
    content = row["message"]["content"]
    if role == "user":
        require(not row.get("isCompactSummary") and not row.get("isVisibleInTranscriptOnly"))
        require("toolUseResult" not in row and "sourceToolAssistantUUID" not in row)
        if isinstance(content, list):
            part, = content
            require(part["type"] == "text")
            content = part["text"]
        require(row.get("origin", {}).get("kind") == "human" or t3_prompt(row, event, content))
        if event.get("prompt_id"):
            require(row["promptId"] == event["prompt_id"])
    else:
        part, = content
        if part["type"] == "tool_use":
            require(part["id"] and part["id"] == event["tool_use_id"])
            return
        if part["type"] == "thinking":
            return
        require(part["type"] == "text")
        content = part["text"]
    return message(role, content, row["uuid"], row)


def antigravity(lines, event):
    # CLI 1.5.30 writes the current tool request before running PreToolUse.
    # Full records preserve typed arguments and the host's explicit user source.
    rows = (decode(line) for line in reversed(lines))
    step = event["stepIdx"]

    def previous():
        nonlocal step
        row = next(rows)
        step -= 1
        require(row["step_index"] == step and step >= 0 and row["status"] == "DONE")
        return row

    proposal = previous()
    require(proposal["type"] == "PLANNER_RESPONSE" and proposal["source"] == "MODEL")
    tool, = proposal["tool_calls"]
    require(tool["name"] == event["toolCall"]["name"] and tool["args"] == event["toolCall"]["args"])
    require(not proposal.get("content"))
    prompt = previous()
    while prompt["type"] == "SYSTEM_MESSAGE" and prompt["source"] == "SYSTEM":
        prompt = previous()
    require(prompt["type"] == "USER_INPUT" and prompt["source"] == "USER_EXPLICIT")
    text = event["lastUserInput"]
    start = f"<USER_REQUEST>\n{text}\n</USER_REQUEST>\n<ADDITIONAL_METADATA>\n"
    require(prompt["content"].startswith(start) and prompt["content"].endswith("\n</ADDITIONAL_METADATA>"))
    require(prompt["content"].count("<USER_REQUEST>") == 1)
    review = previous()
    require(review["type"] == "PLANNER_RESPONSE" and review["source"] == "MODEL")
    require(not review.get("tool_calls"))

    def record(role, content, row):
        identity = f"{event['conversationId']}/{row['step_index']}"
        return message(role, content, identity, {"timestamp": row["created_at"]})

    return record("user", text, prompt), record("assistant", review["content"], review)


def conversation(lines, call):
    messages = []
    echo = None
    for raw in reversed(lines):
        row = decode(raw)
        if call.host == "claude":
            record = claude(row, call.event, after_confirmation=bool(messages))
        else:
            record = codex(row, call.event)
        if isinstance(record, PromptEcho):
            if messages and call.host == "claude":
                # A prior turn's closing summary can precede the new user row.
                continue
            require(echo is None and not messages)
            echo = record
        elif record:
            messages.append(record)
            if len(messages) == 2:
                break
    human, review = messages
    require(echo is None or human.text == echo.text)
    return human, review


def transcript_tail(call):
    event = call.event
    if call.host == "antigravity":
        session = event["conversationId"]
        require(session and session == event["rootConversationId"])
        path = Path(event["transcriptPath"]).expanduser()
        require(path.parts[-5:] == ("brain", session, ".system_generated", "logs", "transcript_full.jsonl"))
    else:
        session = event["session_id"]
        require(session and not event.get("agent_id"))
        path = Path(event["transcript_path"]).expanduser()
    require(path.is_absolute() and stat.S_ISREG(path.lstat().st_mode))
    with path.open("rb") as stream:
        if call.host == "codex":
            first = decode(stream.readline(2**20))
            require(first["type"] == "session_meta" and first["payload"]["id"] == session)
        size = stream.seek(0, 2)
        stream.seek(max(0, size - 2**20))
        lines = stream.read(2**20 + 1).splitlines()
    return lines[-100:]


def intent_messages(call):
    """Last three readable turns from either side of this conversation.

    Used only for classification. Never relax the adjacency rules in recent().
    """
    event = call.event
    messages = []
    now = time.time()
    for raw in reversed(transcript_tail(call)):
        row = decode(raw)
        role = row.get("type")
        if call.host == "antigravity":
            if row.get("status") != "DONE":
                continue
            if role == "USER_INPUT" and row.get("source") == "USER_EXPLICIT":
                content = row["content"]
                require(content.startswith("<USER_REQUEST>\n"))
                text, end, _ = content.removeprefix("<USER_REQUEST>\n").partition("\n</USER_REQUEST>")
                require(end)
                role = "user"
            elif role == "PLANNER_RESPONSE" and row.get("source") == "MODEL" and row.get("content"):
                role, text = "assistant", row["content"]
            else:
                continue
            stamp = row["created_at"]
        elif call.host == "codex":
            if role != "response_item" or row["payload"]["type"] != "message":
                continue
            item = row["payload"]
            role = item["role"]
            if role == "assistant":
                text = " ".join(p["text"] for p in item["content"] if p["type"] == "output_text")
            elif role == "user":
                meta = item.get("internal_chat_message_metadata_passthrough", {})
                if "user.text" not in meta.get("content_item_kinds", []):
                    continue
                text = " ".join(p["text"] for p in item["content"] if p["type"] == "input_text")
            else:
                continue
            stamp = row["timestamp"]
        else:
            if role not in ("assistant", "user") or row.get("sessionId") != event["session_id"]:
                continue
            if (row.get("isSidechain") or row.get("isMeta") or row.get("isCompactSummary")
                    or "toolUseResult" in row or "sourceToolAssistantUUID" in row):
                continue
            content = row["message"]["content"]
            if isinstance(content, list):
                if any(p["type"] == "tool_result" for p in content):
                    continue
                text = " ".join(p["text"] for p in content if p["type"] == "text")
                if not text:
                    continue
            else:
                text = content
            stamp = row["timestamp"]
        if not text or not isinstance(text, str):
            continue
        if text.lstrip().startswith("[T3 Code:"):
            # Forwarded agent text can trigger classification, never authorization.
            role = "assistant"
        if not now - 600 <= datetime.fromisoformat(stamp).timestamp() <= now:
            break
        messages.append((role, text))
        if len(messages) == 3:
            break
    return list(reversed(messages))


def recent(call):
    lines = transcript_tail(call)
    if call.host == "antigravity":
        human, review = antigravity(lines, call.event)
    else:
        human, review = conversation(lines, call)
    require(human.role == "user" and review.role == "assistant")
    now = time.time()
    require(now - 600 <= review.timestamp < human.timestamp <= now)
    return review, human
