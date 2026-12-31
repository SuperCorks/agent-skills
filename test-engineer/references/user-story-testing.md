# Focused user-story testing

Use this for changes a user or the client's staff will see or rely on, including data imports, re-syncs, configuration, translations, and quick fixes, and for journey audits. A change nobody calls a feature (an import, a sync, a setting, a translation) still changes what someone sees. The unit of coverage is a person's completed outcome, including the transitions that connect features. Existing unit, integration, visual, and security checks remain useful; this method supplies evidence for the connected behavior they may not exercise.

## Choose stories from evidence

Start with the request, acceptance criteria, actual entry points, and relevant bug reports. When the user or a client reported a problem on a specific record, link, order, or account, include that exact case: replay it read-only, on an authorized and sanitized clone, or on a test fixture with its exact shape, through to the screen where they use the result. Seeded data that does not have its shape does not prove the fix. Evidence from a real record (screenshots, recordings, logs) shows customer data: redact it or recreate the case with test data before attaching it to a PR or anything shared. When reports are available, group them by the failed transition or invariant, such as lost state after authentication, stale responses after an input changes, or customer data failing to reach staff. Deduplicate repeated reports. Treat related variants as hypotheses to test, not additional confirmed defects.

For each affected story, record a compact row or equivalent notes:

| Field | What to capture |
| --- | --- |
| Actor and goal | Who acts, and what useful result they need |
| Starting state and entry | Role/authentication, existing or fresh data, and the actual route or control used |
| Continuous path | Actions and boundaries traversed, including another surface or role when part of the outcome |
| Completion and invariants | Visible result, durable result, and data that must survive unchanged |
| Material variants | Variants selected from "Select variants by the failure pattern" below |
| Evidence and status | Build/environment, real versus simulated boundaries, artifacts, and pass/fail/blocked/not run |

For an extensive audit, prioritize core outcomes and the patterns in reported failures, then broaden to adjacent common patterns. For a small fix, keep this to the affected story and variants that could invalidate the fix. Do not turn the matrix into a mandatory whole-product sweep.

## Check what existing tests really prove

Read the actions and assertions, not only test names or aggregate pass counts. Identify where each test starts, what it seeds or mocks, where it stops, and what result it verifies.

- Separate tests for form submission and a pre-seeded staff record leave the handoff between them unproven.
- A redirect, toast, HTTP 200, or screenshot may prove an intermediate state without proving completion. Check the operation's actual result and, when state changes, its durable readback.
- A test that reloads and then manually reselects the product cannot prove that selection survived reload.
- Existing skips, hidden mobile controls, and provider mocks can leave whole paths unexecuted even in a green suite.

Reuse sound existing coverage. Add a focused journey where the connection is missing, rather than duplicating every component test.

## Execute the same story through completion

1. Establish the baseline on the intended build and environment. Use the repository's supported runtime and browser controls; confirm readiness and authentication before interpreting a failure.
2. Start at the user's real entry point and drive the public actions in order. Setup may seed prerequisites, but do not inject the result of the transition being tested or replace a broken UI step with an API call and still call the journey complete.
3. Carry the same record, design, order, or other state through the flow. When changing roles or surfaces, follow its identity and verify the relevant content, not merely that some record exists.
4. Verify the visible outcome plus a read-only second view of important persisted values. Reload or leave and re-enter when persistence is part of the story. Assert meaningful payloads/content, totals or quantities, ownership, and exactly-once effects where applicable.
5. Run the selected variants. Capture the failing step, expected versus actual behavior, and enough UI/network/storage evidence to distinguish the defect from the harness.
6. If fixing is authorized, preserve a failing reproduction, fix the cause, and rerun the same path before the relevant broader suite. Add a durable regression when proportionate; otherwise retain a repeatable script or browser recipe with its evidence.

Keep external boundaries explicit. A real app and database with simulated OAuth or payment delivery can prove the local continuation and downstream processing, but cannot prove the live provider integration. Use safe test targets; a request to test a story does not authorize a real purchase, outbound message, or production workflow mutation. If a consequential boundary cannot be exercised, report the boundary and partial evidence instead of claiming the whole live journey passed.

## Select variants by the failure pattern

Use the relevant cases, not a blanket Cartesian product:

- **Authentication, entry points, and user segments:** anonymous action → sign-in → return → original intent resumes; compare fresh and returning sessions and materially different routes exposing the same action. A shared Save control may have different readiness on a product page and an editor. For a new screen or entry point, list the kinds of users who reach it (roles, plans, lifecycle stages): each segment that should have it sees it, and each that should not does not see the link. Whenever the rule restricts access (role, plan, or lifecycle stage such as suspended), also open the protected route or action directly as an excluded user and confirm it is denied.
- **Timing and stale state:** hold a response while the user changes or clears input, then release it after the newer state exists. Check for premature effects and verify the final outcome. For reversible actions, try Skip → Undo → Skip again with the earlier refresh still pending. Watch for even a brief stale confirmation, then reload and verify the last action persisted. Use controlled responses and observable readiness instead of sleeps.
- **Sign-out scope:** start two independent sessions for the same account. Sign out of one, then try refreshing each session and accessing protected content. For local sign-out only the first session should lose access. For sign-out everywhere both should lose access. Use the product's promised revocation timing.
- **Recovery:** fail the actual operation → honest unsaved/error state → retry → durable success → refresh. Check that recovery preserves user input and does not duplicate a submission, payment, or save where duplication matters.
- **Editing and availability:** change an earlier choice after reaching review; verify dependent options, quantities, pricing, and final payload are updated or clearly invalidated. Include valid → invalid/empty → valid when that is the risky transition.
- **Multiple items, tiers, and roles:** create distinct items, complete the combined flow, and verify each retains its identity and content downstream. Follow customer-created data into the staff view when that handoff is part of the story. For pricing and discounts, put the item-level tiers that can coexist in one cart with a full-price item, and test mutually exclusive tiers (account plans, one-per-order codes) in separate eligible carts. When a price depends on a product's shape (front only, back only, both), cover each shape that changes the price.
- **Responsive interaction:** repeat material paths where controls or navigation differ by viewport or input method. Use the controls a user can actually see; forcing a click on a hidden desktop control does not prove mobile usability. Include the shortest common phone screen when controls are pinned or overlaid, and the longest translation at phone width when copy or languages change.
- **Platforms (native apps, or UI shipped to more than one client):** start from the clients the change actually ships to (iOS, Android, web, desktop). Prove it first on the platform the user tests on, when the project's AGENTS.md names one, then on each other affected client; a change that ships to both mobile platforms is tested on both. Native apps need a device or simulator. A responsive web change needs a real browser at phone width, not iOS and Android builds.
- **Real data shape and volume:** when a feature depends on what the data looks like, run it against the affected real account (read-only, or an authorized and sanitized clone) or a production-shaped dataset at realistic scale, not only a small seed. A feature built for one kind of record can be invisible to a user who has only another kind.
- **Repeat and switch (forms, entry-logging screens, and account-scoped screens):** do the same action twice in a row, switch accounts, and sign out and back in. Check that forms reset, nothing leaks from the previous account, and the result appears on the next screen the user opens.
- **Staff and admin tools:** for data or settings the client's staff maintain after launch, run the story through the tool they use (bulk import or CSV, bulk editor, theme or admin settings), including switching the feature off, and never against live settings or data. Theme-only changes can use a duplicate theme; imports, bulk edits, and store-wide settings need a separate staging store or an authorized and sanitized data clone, because a duplicate theme still shares the live catalog.
- **Other readers of changed data:** after a migration, re-sync, bulk write, or import, open the other screens, reports, and syncs that read the same data.
- **Caches (cached pages or data, or a speed claim on a path a cache can affect):** check a cold request, not only warm runs: confirm the miss (a cache-status header, a fresh cache key, or an isolated cache) before calling a run cold, then repeat the same request for the warm path. When a release must invalidate existing entries, request an affected URL before deploying and check that the same URL's first response afterwards is fresh. Confirm which events purge each cache (code releases, data edits, imports).
- **Release builds:** for native configuration, plugins, deep links, widgets, and notifications, test a release-configuration build, not only the development client, and tap every link a widget or notification opens.
- **Interaction states (actions the user can trigger while a menu, panel, or dialog is open):** repeat the action with that overlay open.
- **Confirmations (any action that shows a success message):** continue past the toast or redirect and check the result on the screen where the user relies on it.

## Isolate and diagnose failures

Own test data, browser sessions, and runtime resources. Use unique identities and clean up owned mutations in failure paths as well as success paths. When a fixture can affect later lists, prices, or screenshots, verify the relevant sequence in the shared suite, not only the test in isolation. Parallelize only independent stories with isolated resources; otherwise serialize shared state.

Classify a failure before changing anything: product behavior, test selector/expectation, environment, or leaked test data. Do not weaken assertions, update screenshot baselines, add skips, or retry the whole story merely to hide a failure. A narrowly identified infrastructure retry must not mask a product error or repeat a consequential action.

## Report the proof boundary

Record each selected story's result and evidence, the tested build/environment, and where the path was mocked, split, blocked, or not run. Distinguish source review, unit evidence, a continuous local journey, and live-provider proof. Keep skipped-case counts and reasons separate from passes; large test totals are not proof of broad user-story coverage.

A story passes only when its named outcome and material invariants were observed. If only individual steps passed, report those steps and the missing connection. A test-only task ends with findings and evidence; it does not silently become an implementation or delivery task.
