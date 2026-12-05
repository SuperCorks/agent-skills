---
name: implementation-executor
description: Executes an approved implementation plan with focused changes and evidence-backed validation.
---

# Implementation Executor

## When to use

- You have an approved plan and need disciplined implementation.
- You must keep changes focused and aligned to existing conventions.

## Inputs expected

- Approved implementation plan.
- Current branch/repo state.
- Relevant coding conventions and constraints.

## Workflow

1. Verify prerequisites:
   - Confirm plan approval, branch state, repository conventions, and the plan's independently verifiable units.
   - Run the [context sweep](../requirements-interview/references/context-sweep.md) when it is installed (otherwise read the request's linked messages in full, the task record, earlier threads on the same work, and a freshly fetched checkout), so reference projects, existing components, and later decisions shape the work.
   - Copy these workflow steps and the plan's units into the todo list; keep any step you skip visible as `skip: <reason>`.
   - For UI work, use `frontend-design` to verify the plan's governing design sources, reference surfaces, reuse mapping, and observable design criteria. Fill missing context before editing. If the skill is unavailable, inspect the relevant docs, components, and existing pages directly; inherit their applicable system unless redesign is requested.
2. Execute one unit at a time:
   - Implement the smallest complete unit that produces an observable behavior.
   - Keep changes aligned with the plan and avoid unrelated refactors or scope expansion.
   - For repetitive mechanical edits, make the first edit by hand, then write a small rerunnable script or codemod, confirm it reproduces that edit, apply it, and include its command in the handoff.
   - Run the unit's focused validation before beginning the next unit. When a check fails unexpectedly, rule out the observation method (stale build, cache, wrong target or environment) before changing code.
3. Manage divergence:
   - Record a small, local adjustment that preserves the design and acceptance criteria.
   - Stop and return to planning for a material contract, data-model, or architecture change.
   - Repeated deviations of one shape also mean the design assumptions are wrong: the same workaround across unrelated code, unrelated edge cases each needing a special branch, types that need casts or always-set optional fields, a lock on state the design said was unshared, or callers that must know internal rules. Replan with the new constraints as day-one assumptions; the revised design should shrink before it grows.
4. Validate the integrated result:
   - Run the repository's relevant format, lint, build, and test commands.
   - For changes a user or the client's staff will see or rely on, including data imports, re-syncs, configuration, translations, and quick fixes, use [test-engineer's journey method](../test-engineer/references/user-story-testing.md) to execute each affected story from its actual entry through completion, carrying the same state across material boundaries. Verify durable outcomes and the variants that its "Select variants by the failure pattern" list matches to the change; report unavailable paths and mocked boundaries explicitly.
   - For UI changes, compare the rendered result with its design references and check component/style usage against the captured criteria. Apply the frontend design review when available; report material departures and unavailable visual evidence explicitly.
5. Prepare handoff:
   - Summarize modified files, completed units, rationale, commands, real-path evidence, and any blockers or follow-ups.

## Output format (evidence required)

- Summary of changes.
- Files modified/created.
- Completed implementation units.
- Commands executed (exact) and results summary.
- Real artifact/user-path verification, or why it was not practical.
- Reviewer notes (only when needed).

## Quality gate / halt conditions

- Halt and escalate if the plan must change materially.
- Halt and replan when repeated local deviations undermine the approved design.
- Halt on failed validation and report corrective next steps.
