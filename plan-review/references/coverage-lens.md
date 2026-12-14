# Coverage lens

Use this lens after the lead has recorded the pre-mortem. Read the code of the systems in `systems.md` and check the plan against the full request, including later scope decisions.

## Validate the predictions

- For each saved ID, trace a real caller and representative input or stored state through the current code, then identify what the proposed step would change. Cite the source of the data shape and the decisive code or guard by file and line. Distinguish observed behavior from the projected result.
- Record the disposition beside the ID in your report. A reachable gap needs a concrete plan amendment or test with a trigger and expected result. Credit existing handling and explicit exclusions. Drop unsupported predictions with a brief reason. When evidence is unavailable, identify the missing check and carry any consequential uncertainty as an assumption.
- Keep the original predictions intact. Continue the checks below for cases the pre-mortem missed. Label later discoveries separately and apply the same evidence standard.

## Edge cases

For each behavior the plan adds or changes, walk the categories that apply. Skip categories that cannot arise and do not pad the list.

- **Inputs:** empty, missing, null, zero, negative, huge, malformed, duplicate, unicode and emoji, whitespace, case differences, and injection-shaped values.
- **State and lifecycle:** first run, rerun, partial completion after a crash, an operation running twice, out-of-order events, stale caches, deleted or archived records, and records created before the change (existing data and migrations).
- **Concurrency:** two users or workers at once, double-clicks and double submits, races between read and write, and retries that duplicate side effects.
- **Failures:** network errors, timeouts, rate limits, third-party outages, partial responses, expired tokens, quota exhaustion, and what the user sees in each.
- **Identity and access:** each role, unauthenticated users, revoked access, multi-tenant boundaries, and shared or impersonated accounts.
- **Time and place:** time zones, DST, date boundaries, locales, currencies, number formats, and right-to-left text when relevant.
- **Scale:** large lists, pagination, long-running jobs, payload limits, and growth over time.
- **Environments and rollout:** local, preview, staging, and production differences; feature flag on and off; version skew during deploy; rollback with new data already written; and mobile or older clients still in the field.
- **Integrations:** webhooks arriving late, twice, or never; API version changes; and sandbox and production behaving differently.

For each case that applies, state whether the plan handles it (quote where), excludes it explicitly, or misses it. A missed case is a finding only when it can actually happen; trace the input or caller that would produce it.

## Documentation impact

- **Docs are linked.** For every system the plan changes, the plan cites that system's governing docs as sources: README, `docs/`, ADRs, AGENTS.md/CLAUDE.md, runbooks, API references and OpenAPI specs, docs sites, and Kernel or Notion project pages. Search the repos yourself for docs the plan missed.
- **Doc changes are planned.** Wherever the plan changes behavior, configuration, setup, a public contract, an operational procedure, or a user-facing flow, it names the doc files and sections that change next to the code change: new docs to write, sections to edit, and docs that become stale or wrong. A plan that changes behavior and lists only code files is incomplete.
- **Docs agree with the plan.** When an existing doc or ADR says the system should work differently from what the plan proposes, flag it. Either the plan reopens that decision on purpose and updates the doc, or the plan is wrong.
- Check the doc kinds that matter here: setup and env var docs, API and contract references, user help and in-app copy, runbooks and on-call notes, changelogs, agent instruction files, and diagrams.

## Report

- Edge case matrix: case, prediction ID if applicable, disposition, plan location or `missing`, caller and input evidence, and suggested handling.
- Documentation map: system, docs linked (yes or no), doc changes planned, and doc changes missing.
- Findings in the shared format. Severity guide: `blocker` for a reachable case that corrupts data, breaks security, or blocks a core flow, or for a contradicted ADR the plan ignores; `warning` for a reachable case with a poor or undefined outcome, or for missing docs on a changed contract or setup step; `nit` for unlikely cases and minor doc gaps.
