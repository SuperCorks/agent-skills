# Local setup, verification and removal

Python 3.11+ on macOS or Linux is sufficient. No SDK or mailbox access is required. Run all examples from the repository root. The examples below pipe synthetic JSON into the local hook. They never invoke the command inside the JSON.

## Verify offline first

```sh
python3 -B -m unittest discover -s agent-hooks/tests -v

python3 -I -B agent-hooks/scripts/hook.py codex --dry-run <<'JSON'
{"hook_event_name":"PreToolUse","tool_name":"Bash","tool_input":{"command":"gswitch run demo -- gws gmail users drafts send"}}
JSON

python3 -I -B agent-hooks/scripts/hook.py claude --dry-run <<'JSON'
{"hook_event_name":"PreToolUse","tool_name":"mcp__gmail__create_draft","tool_input":{}}
JSON

python3 -I -B agent-hooks/scripts/hook.py antigravity --dry-run <<'JSON'
{"hookEventName":"PreToolUse","toolCall":{"id":"test","name":"call_mcp_tool","args":{"ServerName":"gmail","ToolName":"send_draft","Arguments":{"draft_id":"synthetic"}}}}
JSON
```

Expect a nested `hookSpecificOutput.permissionDecision` of `deny`, then `{}`, then a top-level `decision` of `deny`. Each exits zero. Dry-run mode blocks recognized sends without consulting Jev, reading mail or consuming approvals. It can still inspect local scripts. It is a blocking test mode, not a passive logger. The tests exercise positive cases with synthetic transcripts, temporary state and a mock transport.

## Optional live Jev test

With explicit approval for synthetic TypeSafe requests and an existing `TYPESAFE_API_KEY`, run `python3 -I -B agent-hooks/tests/live_jev.py --live`. This makes 18 API requests with fixed synthetic data and no host or mailbox calls. Five cases cover command intent and 13 cover authorization. Negative authorization fixtures exercise Jev directly even though the guard would reject them locally. A passing run only covers these examples. Keep the 0.99 authorization threshold and local checks in place.

## Enable only after separate approval

Confirm the hosts, scope, trusted install location and permission to submit the [sanitized evidence](email-guard.md) to TypeSafe. Installation or skill discovery alone does not enable a hook. Do not change Gmail scopes, trust settings, API keys or other permissions as part of a test.

1. Use a stable, user-controlled copy of the skill, normally `~/.agents/skills/agent-hooks`. Keep the entire scripts directory together. Use the real absolute paths of the reviewed Python executable and hook script. Do not use a project-relative interpreter or an editable checkout controlled by a different user. Roll a hook change out to a host only after it is on `main`, with `skills-installer --update` on that host's skill checkouts. Never cherry-pick into an installed copy: the duplicate commits block every later update.
2. Inspect existing hooks, including workspace and plugin sources, for duplicates and argument rewrites. Back up the target configuration privately. Merge only the entry below and review the diff. Keep all other events and matchers. Avoid automatic shell interpolation of hook input.
3. Start with the offline command. After approval for live evaluation, provide `TYPESAFE_API_KEY` to the hook through the host's approved secret mechanism or an existing private environment. Never put the key in JSON, command arguments, logs or the repository. Remove only the ` --dry-run` suffix. Missing keys deny sends.
4. Keep the hook synchronous, with a host timeout of 10 seconds. The parent allows the worker four seconds for stdin, parsing, local checks and network combined. The HTTP socket timeout is 1.5 seconds. Worker errors, malformed output and timeouts produce a fixed denial. A missing interpreter, host timeout or parent crash can still bypass the hook.

### macOS hosts without a login shell

A successful shell test does not prove a desktop hook inherited the same environment. When the host lacks `TYPESAFE_API_KEY`, an approved installation can reference an existing TypeSafe generic password in Keychain. Use a private `~/.agent-hooks/` directory (0700) and a user-owned `typesafe-keychain.json` file (0600) inside it containing only the two existing lookup labels, for example `{"service":"Example TypeSafe","account":"demo"}`. Never put the secret in this file. The hook does not source shell profiles, search other entries, store keys or change permissions. It allows 750 ms for the lookup. Missing access denies verification. To remove this fallback, remove only that reference file and retain the Keychain item and replay ledger.

### Codex and T3

Append this single object to `hooks.PreToolUse` in `$CODEX_HOME/hooks.json` (normally `~/.codex/hooks.json`). Create missing containers only. Check for equivalent TOML registrations. Review the exact command in `/hooks` and trust it only after approval. A changed command needs review again.

```json
{
  "matcher": "",
  "hooks": [{
    "type": "command",
    "command": "\"/absolute/python3\" -I -B \"/absolute/agent-hooks/scripts/hook.py\" codex --dry-run",
    "timeout": 10
  }]
}
```

[Codex hooks](https://developers.openai.com/codex/hooks) expose unified exec as Bash and can expose local MCP and other function calls. The adapter also checks `exec_command`, `functions.exec` and visible nested code. T3 must use a provider that actually loads the hook on the execution machine. Hosted tools and subsequent `write_stdin` calls can bypass it. Execution failures may fail open. The verifier requires a matching rollout session, current turn, a final assistant response and a user text item with user provenance. Missing or changed transcript formats deny sends.

### Claude Code

Append this object to `hooks.PreToolUse` in the selected Claude profile's `settings.json`. Check the provider's configured home first. Standalone Claude normally uses `~/.claude`, while T3 can use a separate home such as `~/.claude_t3`. Preserve existing settings. Current [Claude Code hooks](https://code.claude.com/docs/en/hooks) support blocking command failure with `onFailure`. Verify support in the chosen version. Skill-injected shell commands can use a separate event and fall outside this check.

Claude normally requires an explicit human origin. When origin is absent, the guard also trusts a local external user prompt from the `t3-code` entrypoint with SDK prompt and turn sources. The prompt and turn prompt IDs must both match the hook's active prompt ID. It accepts a string or a single text block. It rejects forwarded T3 messages, tool results, sidechains, summaries and metadata prompts. Other SDK clients still need explicit human provenance.

```json
{
  "matcher": "",
  "hooks": [{
    "type": "command",
    "command": "\"/absolute/python3\" -I -B \"/absolute/agent-hooks/scripts/hook.py\" claude --dry-run",
    "timeout": 10,
    "onFailure": "block"
  }]
}
```

### Google Antigravity

Merge this named entry at the top level of `~/.gemini/config/hooks.json` or the approved workspace's `.agents/hooks.json`. Check for an existing name before merging. [Antigravity hooks](https://antigravity.google/docs/hooks/) use camelCase events and a top-level denial. User and workspace hooks fail open on execution errors, nonzero exits and timeouts.

```json
{
  "agent-hooks-email-guard": {
    "PreToolUse": [{
      "matcher": "",
      "hooks": [{
        "type": "command",
        "command": "\"/absolute/python3\" -I -B \"/absolute/agent-hooks/scripts/hook.py\" antigravity --dry-run",
        "timeout": 10
      }]
    }]
  }
}
```

The adapter reads `toolCall.name` and `toolCall.args`, including `run_command.CommandLine` and lazy `call_mcp_tool` calls. The CLI 1.5.30 reader checks the conversation path, sequential steps in `transcript_full.jsonl`, the pending tool name and arguments, the previous model review, and an explicit `USER_INPUT` matching `lastUserInput`. An unknown format, additional tool calls or missing root conversation evidence block sending. The public hook contract does not guarantee the transcript schema. Retest after upgrades and for each IDE or ACP host.

## Verify inside an approved host

Reload or restart the host and inspect active hooks. Confirm the entry appears once, then use a harmless shell probe such as `printf '%s\\n' 'gmail.users.drafts.send'` in a synthetic session. It must be denied. A plain `printf hello` must reach normal permission checks. Repeat for each provider, including the actual T3 route. For MCP coverage use a local inert test double with no credentials or mailbox connection. Never probe with a real send, even in dry-run mode. If a probe runs unexpectedly, consider that route uncovered. Inspect host diagnostics locally without copying transcripts, commands or secrets into logs or reports.

## Remove

Remove only the matching command object and any newly empty containers it owned. For Antigravity remove only the named entry if it is still exclusively this hook. Compare the resulting diff with the backup, keeping unrelated edits made since installation. Reload, confirm the registration is gone and recheck the other hooks. Leave shared credentials, installed skills and replay markers untouched. A configuration rollback cannot undo mail already sent.
