---
name: feature-dev
description: Single-agent staged workflow for robust feature development from discovery through implementation, validation, and delivery.
---

# Feature Development Workflow

Use this skill to run an end-to-end feature workflow without assuming runtime subagents. Copy the workflow stages into the todo list and keep any stage you skip visible as `skip: <reason>`.

## When to use

- You need to implement a feature or bug fix with clear quality gates.
- The task needs planning, coding, testing, and delivery in one guided flow.
- You want deterministic stage outputs and explicit halt conditions.

For a diagnosis-only request, use `bug-diagnosis` and stop after evidence-backed cause analysis unless the user also asks for a fix.

## Inputs expected

- User request and success criteria.
- Repository context (current behavior, architecture, constraints).
- Applicable non-functional requirements (security, performance, compatibility).

## Workflow

1. Discovery and intent lock:
   - Run the [context sweep](../requirements-interview/references/context-sweep.md) when it is installed (otherwise read the request's linked messages in full, the task record, earlier threads on the same work, and a freshly fetched checkout). Ask the user about any "confirm before building" choice it lists.
   - Restate the problem, constraints, and observable definition of done.
   - Ask clarifying questions only if they materially affect implementation.
   - Use `requirements-interview` when available for unresolved intent or requirements. Reuse existing context, distinguish observed behavior from intended behavior and inferred assumptions, and stop questioning once the next step is actionable. Carry consequential uncertainty into the plan without adding a new approval gate.
2. Codebase exploration:
   - Map relevant entry points and trace the current behavior through its user-facing path.
   - For UI work, use `frontend-design` to establish the governing design sources, comparable surfaces, reuse mapping, and observable design criteria before implementation. If unavailable, capture those facts directly from project docs, components, and relevant pages; preserve the existing system unless redesign is requested.
3. Plan and approval gate:
   - Produce a concrete plan split into vertical units that each deliver and verify a coherent behavior, rather than separate layer-by-layer batches.
   - For changes a user or the client's staff will see or rely on, including data imports, re-syncs, configuration, translations, and quick fixes, define the affected complete stories using [test-engineer's journey method](../test-engineer/references/user-story-testing.md): actor, actual entry, carried state, completion, and the variants that its "Select variants by the failure pattern" list matches to the change. Carry these into the validation plan.
   - Halt before coding if scope or requirements are ambiguous.
4. Implement and verify by unit:
   - Apply the smallest complete vertical unit that matches the approved plan, then run its focused checks before continuing.
   - Avoid unrelated refactors and keep incomplete scaffolding from becoming the only evidence of progress.
   - A material plan deviation, or repeated deviations of one shape, is a replan signal: the same workaround across unrelated code, unrelated edge cases each needing a special branch, types that need casts or always-set optional fields, a lock on state the design said was unshared, or callers that must know internal rules. Stop and redesign with the new constraints as day-one assumptions rather than accumulating patches; the new design should shrink before it grows.
5. Validate the product:
   - Run project-appropriate lint, build, and test checks.
   - Execute the planned stories continuously on the real artifact through their material boundaries and durable outcomes. Use `test-engineer` for evidence and triage; report unavailable paths and simulated boundaries explicitly. Compilation, isolated page checks, and unit tests alone do not prove the connected behavior.
   - For UI changes, apply the frontend design review against the captured criteria and reference surfaces. Record source and rendered evidence separately, including any visual checks that remain unavailable.
   - Perform targeted security and maintainability review. For a substantial or risky diff, offer `pre-pr-review` for an independent multi-reviewer pass.
6. Documentation and handoff:
   - Update user-facing docs when behavior changes.
   - Summarize changes, checks run, real-path evidence, and follow-up items.

## Output format (evidence required)

- Problem summary.
- Definition of done.
- Implementation plan and completed vertical units.
- Files changed.
- Commands executed (exact) and results summary.
- Real artifact/user-path verification, or why it was not practical.
- Risks and follow-ups.

## Quality gate / halt conditions

- Halt if required requirements are unknown or contradictory.
- Halt if validation checks fail and report root cause plus next corrective action. If two corrective attempts sharing one assumption have failed, test that assumption before a third.
- Stop and return to planning when implementation materially diverges from the design or repeated deviations invalidate its assumptions.
- Do not claim orchestration of runtime subagents; use staged execution only.

## Specialist skill references (manual/conditional)

- Planning-heavy tasks: use `architect-planning`.
- Architecture mapping: use `codebase-explorer`.
- UI context, implementation, and visual verification: use `frontend-design`.
- Diagnosis without an authorized fix: use `bug-diagnosis`.
- Security review: use `security-guidance`.
- Test strategy and execution: use `test-engineer`.
- Maintainability review: use `pr-review-guidelines`.
- Docs updates: use `docs-maintainer`.
- Refactor-only tasks: use `code-simplifier`.
- Branch/PR gates: use `git-workflow-gates`.
