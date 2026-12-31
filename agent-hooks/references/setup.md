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

Expect a nested `hookSpecificOutput.permissionDecision` of `deny`, then `{}`, then a top-level `decision` of `deny`. Each exits zero. Dry-run mode blocks every recognized send without looking for an approval. It can still inspect local scripts. It is a blocking test mode, not a passive logger. The tests cover approved sends with synthetic transcripts.

## Enable only after separate approval

Confirm the hosts, scope and trusted install location. Installation or skill discovery alone does not enable a hook. Do not change Gmail scopes, trust settings or other permissions as part of a test.

1. Use a stable, user-controlled copy of the skill, normally `~/.agents/skills/agent-hooks`. Keep the entire scripts directory together. Use the real absolute paths of the reviewed Python executable and hook script. Do not use a project-relative interpreter or an editable checkout controlled by a different user. Roll a hook change out to a host only after it is on `main`, with `skills-installer --update` on that host's skill checkouts. Never cherry-pick into an installed copy: the duplicate commits block every later update.
2. Inspect existing hooks, including workspace and plugin sources, for duplicates and argument rewrites. Back up the target configuration privately. Merge only the entry below and review the diff. Keep all other events and matchers. Avoid automatic shell interpolation of hook input.
3. Start with the `--dry-run` command. After approval to enable it, remove only the ` --dry-run` suffix. The guard needs no key or network access.
4. Keep the hook synchronous, with a host timeout of 10 seconds. The parent allows the worker four seconds. A timeout denies the call only if the worker had already recognized a send. Worker errors and malformed output deny it. A missing interpreter, host timeout or parent crash can still bypass the hook.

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

[Codex hooks](https://developers.openai.com/codex/hooks) expose unified exec as Bash and can expose local MCP and other function calls. The adapter also checks `exec_command`, `functions.exec` and visible nested code. T3 must use a provider that actually loads the hook on the execution machine. Hosted tools and subsequent `write_stdin` calls can bypass it. Execution failures may fail open. For a script run by `exec`, Codex calls the hook again for each command inside it, so the guard checks those calls instead of the script. An approval must be a user text item in the matching rollout. A missing or changed transcript format denies sends.

### Claude Code

Append this object to `hooks.PreToolUse` in the selected Claude profile's `settings.json`. Check the provider's configured home first. Standalone Claude normally uses `~/.claude`, while T3 can use a separate home such as `~/.claude_t3`. Preserve existing settings. Current [Claude Code hooks](https://code.claude.com/docs/en/hooks) support blocking command failure with `onFailure`. Verify support in the chosen version. Skill-injected shell commands can use a separate event and fall outside this check.

Claude normally requires an explicit human origin. When origin is absent, the guard also trusts a local external user prompt from the `t3-code` entrypoint with an SDK prompt source. It also reads messages typed while the agent works and answers to question cards. It rejects forwarded T3 messages, tool results, sidechains, summaries and metadata prompts. Other SDK clients still need explicit human provenance.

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

The adapter reads `toolCall.name` and `toolCall.args`, including `run_command.CommandLine` and lazy `call_mcp_tool` calls. The reader takes explicit `USER_INPUT` and model messages from `transcript_full.jsonl` in the root conversation. An unknown format blocks sending. It doesn't check for repeated sends on this host. The public hook contract does not guarantee the transcript schema. Retest after upgrades and for each IDE or ACP host.

## Verify inside an approved host

Reload or restart the host and inspect active hooks. Confirm the entry appears once, then run `false && gws gmail users drafts send` in a synthetic session. It must be denied, and it can't send even where the hook is missing. A plain `printf hello` must reach normal permission checks. Repeat for each provider, including the actual T3 route. For MCP coverage use a local inert test double with no credentials or mailbox connection. Never probe with a real send, even in dry-run mode. If a probe runs unexpectedly, consider that route uncovered. Inspect host diagnostics locally without copying transcripts, commands or secrets into logs or reports.

## Remove

Remove only the matching command object and any newly empty containers it owned. For Antigravity remove only the named entry if it is still exclusively this hook. Compare the resulting diff with the backup, keeping unrelated edits made since installation. Reload, confirm the registration is gone and recheck the other hooks. Leave shared credentials and installed skills untouched. A configuration rollback cannot undo mail already sent.
