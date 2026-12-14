"""Synchronous PreToolUse entry point. Keep policy failures inside the host deadline."""
import json
from pathlib import Path
import subprocess
import sys


def denial(host):
    reason = ("Email guard could not verify a single authorized send. Keep the draft "
              "unsent. Check the hook and present the exact final email for confirmation.")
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
        if result.returncode == 0 and result.stdout == b"pass\n":
            return {}
    except Exception:
        pass
    return denial(host)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from agent_hooks.policy import check
        from agent_hooks.hosts import decode

        raw = sys.stdin.buffer.read(2**20 + 1)
        if len(raw) <= 2**20 and check(sys.argv[2], decode(raw), offline=sys.argv[3] != "live"):
            print("pass")
    else:
        host = sys.argv[1] if len(sys.argv) > 1 else ""
        decision = denial(host)
        if sys.argv[2:] in ([], ["--dry-run"]):
            decision = run(host, "--dry-run" in sys.argv)
        print(json.dumps(decision))
