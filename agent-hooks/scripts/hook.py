"""Synchronous PreToolUse entry point. Keep policy failures inside the host deadline."""
import json
from pathlib import Path
import subprocess
import sys


# Tell the agent what to do next. It must be able to recover without the user
# whenever the user has already approved the email.
REASONS = {
    "input": "The host supplied incomplete or invalid hook input.",
    "worker": "The local check failed or returned an invalid result.",
    "timeout": "This sends an email, and checking it took too long. Try once more.",
    "dry_run": "Dry-run mode blocks every recognized send.",
    "delegated": "A subagent can't send email. Return the draft to the main thread.",
    "unreadable": "This sends an email whose final text can't be read from the command. Use one command with the text "
                  "written out: gws gmail +send, +reply or +reply-all with --body '...' or --body \"$(cat file)\". "
                  "If the user already said to send it, that approval still counts.",
    "context": "This sends an email, but the conversation can't be read to find the user's approval. Keep it as a draft.",
    "confirmation": "The user's latest message doesn't say to send this email. Show the final version and ask. "
                    "A plain \"send it\" is enough.",
    "withdrawn": "The user just sent a message that stops this. Read it before doing anything else.",
    "changed": "The user hasn't seen this exact subject, text or link. Show this version and ask again, "
               "or send the version they approved.",
    "superseded": "The user saw a newer version of this email. Send that version, or show this one and ask again.",
    "recipients": "The user hasn't seen everyone this goes to. Show every To, Cc and Bcc address, or say it's a reply "
                  "to all, and ask again.",
    "left_out": "This reply can miss someone the user saw in Cc, because gws doesn't always keep the original list. Put "
                "every Cc address in --cc. Repeating one that's already on the thread is fine. The approval still counts, so don't ask again.",
    "attachments": "An attachment is missing, wasn't named to the user, or changed after they approved. "
                   "Name each file and ask again.",
    "sent": "This exact email already went out after this approval. Don't send it twice.",
}


def denial(host, code="input"):
    # Only fixed messages cross the process boundary. Never echo inputs or errors.
    reason = "Email guard: " + REASONS.get(code, REASONS["worker"])
    if host == "antigravity":
        return {"decision": "deny", "reason": reason}
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }}


def run(host, dry_run=False, deadline=4):
    # The child reads stdin directly, so the deadline also covers stuck input. It
    # prints "read" after parsing and "send" once it recognizes an email.
    try:
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--worker", host,
             "offline" if dry_run else "live"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=deadline,
        )
        steps = result.stdout.decode().split()
        if result.returncode == 0 and steps:
            if steps[-1] == "pass":
                return {}
            if steps[-1] in REASONS:
                return denial(host, steps[-1])
    except subprocess.TimeoutExpired as expired:
        # A slow check is only a reason to stop something that sends email.
        return {} if (expired.stdout or b"").split() == [b"read"] else denial(host, "timeout")
    except Exception:
        pass
    return denial(host, "worker")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from agent_hooks.policy import decide
        from agent_hooks.hosts import decode

        raw = sys.stdin.buffer.read(2**25 + 1)
        try:
            event = decode(raw) if len(raw) <= 2**25 else None
        except ValueError:
            event = None
        print("read", flush=True)
        code = decide(sys.argv[2], event, offline=sys.argv[3] != "live", found=lambda: print("send", flush=True))
        print("pass" if code is None else code)
    else:
        host = sys.argv[1] if len(sys.argv) > 1 else ""
        decision = denial(host)
        if sys.argv[2:] in ([], ["--dry-run"]):
            decision = run(host, "--dry-run" in sys.argv)
        print(json.dumps(decision))
