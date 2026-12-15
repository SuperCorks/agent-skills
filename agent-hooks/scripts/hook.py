"""Synchronous PreToolUse entry point. Keep policy failures inside the host deadline."""
import json
from pathlib import Path
import subprocess
import sys


REASONS = {
    "input": "The host supplied incomplete or invalid hook input.",
    "worker": "The local check failed or returned an invalid result.",
    "timeout": "The local check exceeded its deadline.",
    "dry_run": "Dry-run mode blocks sends without using approval.",
    "tool": "This send tool does not expose the complete final email.",
    "command": "A command or code snippet contains a send operation that cannot be verified.",
    "script": "A script or imported helper contains an email send that cannot be verified.",
    "opaque": "A mail-related operation could not be inspected or lacks recent context.",
    "intent": "Jev identified a likely send. This operation cannot be matched to an exact review.",
    "intent_service": "Jev could not classify a possible mail operation. Check service availability.",
    "draft": "The send lacks a complete supported message, sender, recipients or readable attachments.",
    "context": "A recent review and human confirmation could not be verified in this session.",
    "changed": "The email, attachments or conversation no longer match the review. Review again.",
    "confirmation": "Explicit confirmation to send this version to every listed recipient is missing.",
    "authorization_service": "Jev could not verify authorization. Check the API key, credits and availability.",
    "authorization": "Jev did not confirm explicit send permission at the required confidence.",
    "ledger": "The local single-use approval store is unavailable or unsafe.",
    "replay": "This confirmation was already used. Review again before retrying.",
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
    # The child reads stdin directly. Bound even stuck reads, DNS and slow HTTP bodies.
    try:
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--worker", host,
             "offline" if dry_run else "live"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=deadline,
        )
        if result.returncode == 0:
            if result.stdout == b"pass\n":
                return {}
            for code in REASONS:
                if result.stdout == (code + "\n").encode():
                    return denial(host, code)
    except subprocess.TimeoutExpired:
        return denial(host, "timeout")
    except Exception:
        pass
    return denial(host, "worker")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from agent_hooks.policy import decide
        from agent_hooks.hosts import decode

        raw = sys.stdin.buffer.read(2**20 + 1)
        try:
            event = decode(raw) if len(raw) <= 2**20 else None
        except ValueError:
            event = None
        code = decide(sys.argv[2], event, offline=sys.argv[3] != "live")
        print("pass" if code is None else code)
    else:
        host = sys.argv[1] if len(sys.argv) > 1 else ""
        decision = denial(host)
        if sys.argv[2:] in ([], ["--dry-run"]):
            decision = run(host, "--dry-run" in sys.argv)
        print(json.dumps(decision))
