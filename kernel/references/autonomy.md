# Autonomy contracts

An organization's autonomy contract supplies its standing answers for the
[management presets](presets.md). When one exists, it replaces `AGENTS.md`
for that organization's tasks (an answer the contract leaves unset is `ask`); without one,
`AGENTS.md` stays the source. Direct user instructions still win over both. Find the contract from:

- the handoff YAML's `organization.autonomyContract` link, read with your API key;
- for a thread started outside Kernel, `GET /api/v1/organizations/{organizationId}/autonomy-contract`
  for the task you link or work on;
- with no task, `GET /api/v1/autonomy-contracts?repository=owner/name` for the repository you work
  in (`data: null` means no contract applies).

When the response's `contract` is null, the organization has no contract: follow `AGENTS.md`, even
though each preset still reports Kernel's own default (`source: "default"`) and merges and
promotions report `no_contract`. Otherwise each answer reports its `source`. Read the contract at launch and refresh it before merges and promotions. The contract also names a browser profile and
Google account for login hand-offs and the reviewers to use by risk; follow them when present.

## Merges and promotions

Before a merge, a push to a staging or deploy branch, or a release,
refresh `GET /api/v1/autonomy-contracts?repository=owner/name&taskId=<task UUID>` for the
destination. Omit taskId for work without a task. Apply the repository's effective answer,
branch lists and release commands, then the organization defaults. Follow project instructions
for `data: null` or `contract: null`. Ordinary feature pushes need no report.

For a covered action use the paired companion. Run `krnl autonomy start owner/repo staging PR-42
--task <task UUID>` or use `production` and the branch or release label. Omit --task without a task.
Use a short label without spaces, arguments or secrets. The companion records the action only.
It does not run it. A recorded automatic start uses one daily slot. Respect windows, blocked
dates, the daily cap, opt-in and kill switch. Ask before a queued or deferred merge when windows
apply and before admin overrides. If the contract or count cannot be read, ask in the thread
before taking an automatic action.

Follow `off` by skipping the action and `ask` by asking in the thread for the specific action and
destination. A direct instruction from the user for that action can override a standing answer.
Only add `--approved` to record that explicit decision. It does not consume an automatic slot.
Never change the contract, kill switch, opt-in or cap yourself. For `recorded`, keep the returned
ID and report `krnl autonomy finish <id> succeeded` after confirmation or `failed` for a confirmed
failure or cancellation before execution. An uncertain result stays outstanding. Reuse the
original ID with `--id` for a lost start response. On `already_recorded`, verify what ran before
doing anything again. Approval stays in the conversation. No Kernel hook or Allow once is needed.
