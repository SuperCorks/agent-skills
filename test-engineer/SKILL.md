---
name: test-engineer
description: Baseline-first testing and focused user-story journeys for correctness, regression safety, before/after claim verification, and evidence-backed coverage reporting, including commonly missed variants (the user's own device and real data, staff tools, cold caches, release builds) and data, configuration, and translation releases.
---

# Test Engineer

## When to use

- Validating implementation against acceptance criteria.
- Driving a behavior change or protecting a reproduced defect with tests.
- Proving or disproving a specific claim, such as "this fixes the bug" or "this is faster".
- Exercising complete user stories and finding gaps between individually tested features.

## Inputs expected

- Intended behavior, acceptance criteria, the reproduced defect, or the claim to check.
- Implementation diff and changed files when an implementation already exists.
- Existing test framework conventions.
- Authorization to change product code when the task includes implementation or a fix.

## Choose a mode

- **Validation mode:** assess an existing implementation against acceptance criteria and relevant regressions.
- **TDD/regression mode:** define a new behavior or reproduced defect at a stable public seam, observe the test fail, then implement or verify the fix.
- **Claim mode:** prove or disprove one stated claim with baseline and treatment evidence from the same setup.

Use only the mode the request needs. A validation task does not automatically authorize implementation changes.
Writing or running a test never expands the user's requested scope: in any mode, change product code only when the user also asked to build or fix it. Otherwise stop after producing the requested test evidence or verdict.

## Focused user-story testing

For changes a user or the client's staff will see or rely on, including data imports, re-syncs, configuration, translations, and quick fixes, or for a journey audit, read [references/user-story-testing.md](references/user-story-testing.md) before selecting coverage. Use it alongside the selected mode. Define the actor, actual entry point, state carried through the flow, and observable completion; execute the affected story continuously through its material boundaries. Include the variants that its "Select variants by the failure pattern" list matches to the change and verify the durable result when state changes. Separate page checks, seeded downstream tests, and mocked provider handoffs do not by themselves prove a complete journey.

Scale coverage to the changed behavior and known failure patterns. A narrow change needs its affected story and material variants; an extensive audit needs a coverage matrix across the requested surfaces. Documentation-only work does not need a browser journey.

## Database permissions

For a new or changed database operation, reuse the project's isolated database tests even if grants are unchanged. Run the changed command as the role the app uses for that path (such as web or worker) and verify the returned or persisted result. Exercise relevant branches such as both insert and conflict update for an upsert. A run as the database owner leaves runtime access unverified. If no safe fixture is available, report which operation and role remain untested.

## Review findings

When a review selects a first regression, start with that case alone. Before running it, state what the requirement guarantees and what other outcomes it allows. Use the smallest realistic trigger and one meaningful observation at a public boundary. Reuse an existing test when it proves the case. Run it separately and verify the failure reason and the repaired result when practical.

If an existing assertion or observed result contradicts the requirement, flag the discrepancy and its evidence. Leave unspecified behavior open. Never rewrite the expectation just to make the test pass. Prove other blockers separately, then complete the wider journey and regression coverage.

A finding names one case; the same code often has more. Before you fix it, list the related cases from the code, not from memory: other fields the same write touches, other sources or input shapes that reach the same logic, and other screens, commands or messages built from the same result. Try the finding's trigger on each. Fix the ones that fail in the same change, with one test that loops over the list when it can. Name any you leave out, and why. Leave code that does not share the trigger alone. When nothing else shares it, say so in a line and move on.

## Workflow

1. Establish the baseline:
   - Run the narrowest relevant existing checks before changing tests or code.
   - Record observed starting failures. Call a failure pre-existing only when a base revision, prior run, or other direct evidence proves that classification; a failure seen only in the current working tree has unknown provenance.
2. Design behavior evidence:
   - For work the user-story section above covers, map acceptance criteria to the focused stories above. Inspect existing assertions to identify which transitions are actually covered before adding tests.
   - Prefer observable behavior through a public API, command, UI boundary, or other stable seam over private implementation details.
   - Cover the acceptance path plus material edge, error, and state-transition cases.
   - Derive expected values independently from the implementation under test; do not reproduce the same algorithm in the assertion.
   - Before keeping a test, ask whether it would still pass if every function it imports returned undefined; if so, strengthen the assertion or delete the test. Warning signs: only weak assertions (`toBeDefined`, `toBeTruthy`, `not.toThrow`), only "mock was called", restating a hand-maintained constant, or asserting fixture data the subject never touched. Assert a literal output or the payload a mock received.
3. Apply the selected mode:
   - In validation mode, run targeted checks and inspect whether they actually prove each acceptance criterion.
   - In TDD/regression mode, capture red-before-green evidence when practical, and confirm red fails for the intended reason before touching product code. If product implementation is authorized, make the narrow change and observe green; otherwise leave the failing test or reproduction as the requested evidence. If the fix already exists or the old behavior cannot be run safely, state why a genuine red run was unavailable instead of fabricating one. When committing, commit the failing test before the fix so history shows red then green.
   - In claim mode, restate the claim falsifiably (condition, metric, threshold). Capture baseline and treatment with the same command, data, and environment, compare the raw artifacts, and return exactly one verdict: `VERIFIED` (moved in the predicted direction by the threshold, no obvious confound), `NOT VERIFIED` (unchanged, wrong direction, or under threshold), or `INCONCLUSIVE` (no valid baseline, noisy signal, or an environment difference). Do not soften a negative result.
4. Use an executable fallback when appropriate:
   - If a durable automated test would be disproportionately brittle, slow, or expensive (it would mostly test mocks, encode implementation details, depend on timing or global state, or need heavy infrastructure for a small fix), do not add it; use a focused script or real-system verification with deterministic inputs and observable assertions.
   - Explain the trade-off, capture the command and result, and remove temporary artifacts. Do not use a fallback merely to avoid a maintainable test.
5. Check configuration values:
   - When the change adds, renames, moves, or depends on configuration (hosted env vars, CI secrets and variables, secret-manager entries), check that each value is stored as the right kind. Only real secrets should be hidden. A URL, ID, or flag stored as a secret can't be read back, so you can't verify where the environment points; flag it as a defect, not a safe default. Secrets that grant access or sign something (API keys, tokens, passwords, client and signing secrets, private keys, credentialed connection strings) belong in the tool's secret store: Vercel Sensitive, GitHub secret, Google Secret Manager, and similar. Non-secrets (URLs, endpoints, domains, public client IDs, account or store IDs, sender addresses, flags) belong in plain, readable variables. The full classification is in `provider-cli-container` ("Classify configuration values: secret or plain").
   - Check that the code reads each value from the place it is stored (for example `vars.NAME` vs `secrets.NAME` in GitHub Actions), and that values pointing at other systems target the environment under test, not a dev, test, or production system by mistake. Report a misclassified or wrong-target value as a finding; a value you cannot read is unverified, not passing.
6. Re-run and triage:
   - Run targeted checks first, then the full relevant suite.
   - Investigate failures and distinguish product defects, test defects, environment failures, and unrelated baseline failures.

## Output format (evidence required)

- Mode used and baseline result.
- Test strategy summary.
- For user-story work: completed paths, each selected variant with its status, evidence, and failed, blocked, skipped, or untested paths; distinguish real and simulated integrations.
- Tests added/updated (files).
- When configuration changed: each value, whether it is stored as a secret or plain, and the system it points at, with any value left unverified.
- In TDD/regression mode, red-before-green evidence or the reason it was not practical.
- In claim mode, the falsifiable claim; baseline, treatment, delta, and threshold for each metric or artifact; one paragraph naming the evidence and any confounds; and the verdict.
- Commands executed (exact) and results summary.
- Failures encountered and resolutions.
- Final gate status: `pass` or explicit blockers (claim mode reports its verdict instead).

## Quality gate / halt conditions

- Any unresolved failing relevant test is a blocker.
- A check you could not run (blocked by the harness, an environment, a missing device, or a login you could not complete after the available sign-in routes and a handoff to the user) is unproven. Report it as not run, never as passed, and say what would run it. The final gate is not `pass` while a selected check is unproven: list it as a blocker, unless the calling workflow accepts it as reported (for example `full-send` accepts a platform other than the user's reported as not verified). A boundary simulated on purpose is reported as simulated, not as a blocker, unless the change alters what crosses it and it touches money, sign-in, or data that could be lost: then it needs a real check or the user's OK before release.
- Skipped, flaky, or fallback-only coverage requires explicit rationale and its residual risk. Make a flaky reproduction deterministic before relying on it.
- Do not claim coverage from assertions coupled to private structure or expected values computed by the same logic under test.
- Do not weaken existing assertions unless the expected behavior changed.
