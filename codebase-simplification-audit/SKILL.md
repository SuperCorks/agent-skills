---
name: codebase-simplification-audit
description: Audit a codebase or bounded subsystem for material structural simplifications without changing it. Use when the user requests a comprehensive simplification audit, not for implementing refactors or ordinary style cleanup.
---

# Codebase Simplification Audit

Produce a read-only, coverage-accountable assessment of opportunities to make the system materially easier to understand, change, or operate. Do not edit code, configuration, tests, documentation, generated files, or repository metadata.

Record the starting worktree state. Keep tool output and scratch data outside the repository, and avoid commands that create repository caches or generated artifacts. If an inspection tool unavoidably writes something, remove only the artifacts created by this audit and verify the user's starting changes remain untouched.

## Set the coverage contract

Before evaluating opportunities:

1. Define the requested scope and exclusions. Code outside the scope may be read as evidence; candidates stay inside it. Tests, fixtures, and test helpers in scope are candidates too, not only evidence.
2. Read the repository's agent instructions and any architecture decisions recorded with their rationale. Where they ask for writes, this audit's no-write rule wins.
3. Inventory its meaningful subsystems from repository structure, manifests, ownership boundaries, runtime entry points, and dependency edges. For each, note where it takes input, produces output, or keeps state: configuration and flags, dynamic wiring (registries, reflection, string dispatch, generated code), stored formats, queues and events, public APIs and CLIs.
4. Publish a coverage contract listing every scoped subsystem. Group only components that share the same representation, owner, and runtime role.

The final report must record `recommend`, `skip`, or `incomplete` for every item in this contract. A sampled review is not a comprehensive audit unless the user explicitly requested sampling. A subsystem is reviewed once its entry points, state, and consumers are traced far enough to decide each credible lead; reading every file is not required, but do not skip core domain handlers, job processors, or secondary sections of large monoliths before marking a subsystem `skip`.

If the user has authorized sub-agents and the contract is too broad for one context, give subsystems to read-only sub-agents with this skill's rules and record format. Keep the baseline and final worktree check, re-check the evidence for every finding you promote, and look for findings that span subsystems yourself.

## Start from required behavior

For each subsystem, name what it must observably do and the constraints it must honor, then ask what state, ownership, and work would still be needed if it were built today to do exactly that. Look first where the current structure differs most.

Use local history as supporting evidence when the checkout has it; never fetch, deepen, or otherwise change the clone, and say where missing history limits a conclusion.

- **Co-change:** modules usually edited in the same commits suggest one concept split across owners. Ignore formatting, generated, lockfile, and bulk commits, and confirm in the current code.
- **Rationale:** before recommending a change, read the commits that introduced or corrected the mechanism. Complexity added for a bug, incident, or edge case is load-bearing until shown otherwise. A recent cleanup commit or ADR explains intent, not current completeness; never clear a file or subsystem from history alone without checking the live code.
- **Change frequency:** which subsystems change most, used only to break ranking ties.
- **Whole-tree invariant sweeps:** before clearing subsystems, run cheap repo-wide searches for cross-cutting invariants recorded in agent instructions or ADRs—such as declared scopes, tokens, enums, or style variables checked against producers and consumers, forbidden transaction, locking, or concurrency escapes, and auth or redaction boundaries. Sweeps catch drifted and deep-file defects that lead-driven reading misses.

## Evaluate material simplifications

Trace how each subsystem represents state, assigns responsibility, and performs its important work. Accept a candidate only when it simplifies at least one of these dimensions:

- **Representation:** removes duplicated models or translations, makes invalid states harder to express, or replaces scattered condition combinations with a clearer domain representation. Includes stored state that could be derived, and data serialized only to be parsed again.
- **Ownership:** establishes one authoritative owner for a rule, lifecycle, or state transition and removes synchronization or ambiguity between competing owners, including phase-named modules (load, validate, transform, save) that each restate the same domain rules, and several flags, promises, or callbacks tracking the same lifecycle fact.
- **Algorithm:** eliminates repeated work, unnecessary passes, incidental coordination, a custom mechanism that can be replaced by a simpler proven primitive, or a dependency whose job the platform, stdlib, or a few lines now cover. Also ask whether a different representation would remove a whole class of errors or special cases.

Common leads. Each is a reason to look, not a finding, and counts only when removing it deletes a state, path, or contract readers must otherwise keep coherent:

- an interface, factory, registry, or plugin point with a single implementation;
- a layer that mostly forwards calls: a candidate if deleting it leaves callers no more complex, earning its keep if its logic would reappear in each caller;
- a flag or option that only ever takes one value, or an old/new path with no remaining producer;
- an internal API or helper used only by tests, docs, or examples;
- a test that cannot fail because it asserts its own fixtures or re-implements the code under test, or a test helper nothing imports;
- the same data walked or rebuilt several times in one operation.

Require exact evidence: relevant files and symbols, the current flow, the duplicated rule or unnecessary mechanism, and the consumers affected. Prefer execution-path evidence over filename inference. Before calling code unused, search the whole tree, including tests, fixtures, config, string or dynamic references, and the surfaces noted in the contract; check whether the search tool's exclusions (ignore files, binary detection, generated or vendored paths) could hide a consumer, and disclose any blind spot left. Being called by other internal code does not prove a need: follow the chain to the shipped behavior, external contract, or operational obligation it serves. Similar code may serve different owners or failure domains, so resemblance alone is not duplication.

Before accepting a candidate, give the best argument for the current design, then show how the simpler design still meets that need or the evidence that the need is gone. "Internal code calls it", "tests cover it", "docs describe it", "it might be reused", and "it touches many call sites" are not arguments on their own. Scale the proof to the blast radius: tracing every consumer of an internal mechanism is enough, while a public API, stored format, or compatibility path needs the full case. Treat as load-bearing unless repository evidence shows otherwise: authorization and trust-boundary checks, security isolation, data-loss protection, compatibility with stored data or older versions, idempotency, ordering, and cancellation guarantees, production-tuned retries and caches, shutdown or rollback cleanup, audit and observability hooks, and accessibility.

Reject candidates that are primarily renaming, formatting, comment churn, file movement, speculative abstraction, abstraction for a single trivial use, fewer lines without lower cognitive or operational cost, or a change that only moves complexity elsewhere. Do not recommend replacing working project conventions merely because another style is preferred. Giving up a reachable capability, supported interface, or stored format is a decision for the user, not a recommendation, unless the user has already accepted it.

## Record coverage decisions

For each contracted subsystem, record:

- `recommend`: the current structure; the proposed simpler structure; why it is material, naming what disappears and what the change adds; evidence; the best argument for the current design and how the proposal answers it; affected consumers; preserved behavior; the smallest check that would expose a wrong assumption; migration/validation needs; and main tradeoff;
- `skip`: what was inspected, what was not, and the concrete reason no material simplification is justified, including complexity that is essential to the problem. A subsystem whose only candidates are unproven is a `skip` that points to them; or
- `incomplete`: what could not be inspected well enough to decide, why, and what would finish it.

If reading and searching the repository can answer an open question, answer it. Otherwise mark the candidate unproven and name the blocker: a fact outside the repository (deployed versions, external consumers, an owner's intent) and the role or code owner who can supply it, or a product decision and what each choice keeps or gives up.

## Consolidate and prioritize

- Merge findings that stem from the same duplicated ownership, representation, or algorithm. Do not count downstream symptoms as separate opportunities.
- Remove proposals made obsolete by a higher-level recommendation.
- In one pass, re-check the code next to each accepted finding. A layer left only forwarding, state that becomes derivable, or a contract left without consumers goes under that finding as a follow-on with its prerequisite named.
- Adversarially verify every promoted finding against the live source, recorded ADRs, and standing invariants before ranking—preferring a fresh read-only verification pass when sub-agents are authorized rather than coordinator self-verification alone—to catch stale citations, overlooked callers, and recommendations that contradict an accepted design decision.
- Rank the remaining recommendations by expected reduction in system complexity, confidence, breadth of benefit, migration risk, and validation cost.
- Keep unproven candidates out of the prioritized list. A proven but risky recommendation stays in it with the risk stated.

## Report

- Scope, exclusions, and coverage contract
- Coverage ledger with `recommend`, `skip`, or `incomplete` for every subsystem
- Deduplicated recommendations in priority order, each with exact evidence and tradeoffs
- Cleared areas where the present design is already appropriately simple, with the evidence
- Up to 10 unproven candidates with their expected leverage, split into those waiting on a fact and those waiting on a decision, with who can resolve each

End with counts for each coverage status, stating plainly if the audit is partial, compare the final worktree state with the recorded baseline, and confirm that no intentional or incidental audit-created repository changes remain. Identify pre-existing user changes that were left untouched.
