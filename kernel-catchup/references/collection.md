### 2. Build the source scope from Kernel

Do not keep a separate source map. Build the scope each run from what Kernel already knows:

- Inbox routing rules that send to this organization (`GET /inbox-sources`, then
  `GET /inbox-sources/{sourceId}/rules` per source): sender emails and domains, Slack channels,
  meeting rules.
- The organization's people (`GET /organizations/{organizationId}/people`, both `data` and
  `onProjects`, then each person with their memberships): emails, domains, Slack member IDs,
  which Slack workspace, and each person's role on the organization and on each of its projects.
- LLM.txt "Systems and code" and "Accounts" lines: repositories, Asana and other account aliases,
  provider gateways. Resources → Communication: channels, agendas, Asana projects.
- The workspace `AGENTS.md` when the run starts inside the client's project.

What is still missing after that (an Asana project, a repository, a Linear team, an agenda doc)
is asked once in the scope line, and becomes an `O` item proposing it for LLM.txt or
Resources → Communication, following the Kernel skill's page conventions.

### 3. Gather

Fan out one read-only collector per source with the harness's native sub-agents, launched in one
message so they run in parallel. Set model and effort on each launch rather than inheriting the
session's: Claude Opus at `medium`, GPT-6.2 Astra at `medium`, or GPT-6.1 Sol at `high`; never
`xhigh` for collecting. Each collector returns ledger rows, not dumps:

```
source | item | date/time | link | evidence (timestamp, short quote or summary) | people
```

[references/sources.md](sources.md) has the recipe for each source: the command,
account, window, pagination, fallback, and which machine it works on. Cover every source in it;
each ends **read**, **partial** (what is missing), **not applicable** (with the reason), or
**failed**.

When a source fails on sign-in, try its fallback, then hand the sign-in to the user (in the
browser or terminal, following the workspace's sign-in handoff rules) and resume once it
succeeds. Mark it failed only when the
user declines or the handoff times out. Failed sources lead the proposal.

Ask once whether anything came through channels no tool reads (WhatsApp, texts, calls, Loom),
and add what the user pastes.
