# Reviewing frontend UX and design

Use this reference for critique, accessibility review, UX audit, design QA, or the final verification pass after implementation.

## Evidence

Prefer, in order:

1. behavior observed in the running interface;
2. screenshots or recordings at named states and viewports;
3. implementation evidence from specific files and lines;
4. inference, labeled when runtime proof is unavailable.

Do not report a preference as a defect. Tie findings to task completion, accessibility, consistency, responsiveness, product intent, or an established design rule.

Separate observed usability failures from hypotheses about users. Use available research, support feedback, or analytics when relevant, but do not invent evidence or infer causation from a metric alone. State what observation or research would resolve a consequential hypothesis; lack of user research alone does not block an otherwise verifiable change.

## Review

Establish the expected behavior, target user, incumbent design system, and scope. Inspect the changed surface beside nearby patterns. When possible, test desktop and narrow/mobile widths plus the primary pointer and keyboard paths, including focus, overlays, dismissal, validation, and state feedback. Report only evidenced findings from the gates below.

For material UI changes, use the task's design context and acceptance criteria. If they are missing or stale, reconstruct the relevant sources and comparable patterns with [existing-system.md](existing-system.md), without changing product code during review-only work. Use its [comparison procedure](existing-system.md#verify-consistency) and record reference/result evidence at named states and viewports. Check page composition as well as component and token usage. Respect explicit redesign scope; infer missing conventions from evidence rather than imposing personal taste.

## Gates

### Usability and information architecture

- The primary task and next action are clear; hierarchy follows user importance rather than implementation structure.
- Navigation, labels, grouping, and progressive disclosure reduce avoidable cognitive load.
- Destructive actions are distinguishable and appropriately confirmed.
- Empty and error states explain what happened and what the user can do next.
- Filters, tabs, pagination, and open panels a user would share or revisit live in the URL, so reload, back, and shared links restore them.

### Complete user journeys and recovery

- Trace the affected user goal from its realistic entry point through prerequisites and handoffs to a recognizable outcome; a working control alone does not prove the task can be completed. Scale the path to the change rather than auditing unrelated flows.
- Check applicable validation, failure, retry, cancellation, and back-navigation paths. Users can correct errors without avoidably losing entered work or repeating completed steps, and retries do not duplicate consequential actions. Use safe fixtures for actions with real-world effects.
- Compare changed navigation, terminology, action placement, and interaction behavior with the established workflow. Flag regressions with concrete evidence of task disruption or a violated product rule; keep authorized redesigns within their intended scope.

### Semantics and accessibility

- Elements use correct native semantics; buttons perform actions and links navigate.
- Headings, landmarks, lists, tables, and form relationships express the visible structure.
- Controls have accessible names; instructions and errors are programmatically associated where needed.
- Keyboard users can reach, operate, and leave every interaction with visible focus and sensible focus management.
- Active overlays expose their role and name, manage focus appropriately, and support expected dismissal.
- Images have appropriate alternatives; decorative media is ignored by assistive technology.
- Color is not the only carrier of meaning, and contrast meets the project's applicable WCAG target.
- Motion respects user preferences and avoids unnecessary vestibular triggers.

### Interaction behavior

- Applicable hover, focus, active, selected, disabled, loading, success, and error states are coherent.
- Feedback prevents duplicate actions and uncertainty.
- Touch targets and spacing support coarse pointers.
- Interaction does not require hover, precise pointing, or an unexplained gesture.
- Form fields use the correct `type`, `inputmode`, `autocomplete`, and `name`; paste is never blocked; errors appear inline at the field; and leaving unsaved input warns first.

### Motion and feedback

Apply when the change adds or alters motion, feedback, gestures, or response time, and for any motion or interaction audit. Details and tested defaults: [motion-and-feedback.md](motion-and-feedback.md).

- Frequent actions respond within about 400 ms; slow work happens behind an immediate result, and no animation makes people wait.
- Motion is scaled to frequency of use and is not stacked on a platform transition that already moves the same content.
- A successful action gets one confirmation on the element that changed; it stays still on refresh, sync, undo, and failure.
- State changes happen in place where possible; drags resist at their limits; overlays dim the background and finish leaving before the next one opens.
- Each step shows only the choices it needs, and frequent targets are large and within reach.
- Animations honour reduced motion read live and keep an equivalent non-motion signal.

### Responsive behavior

- Content reflows without clipping, accidental horizontal scrolling, collision, or unreadable wrapping.
- Critical actions remain available as space contracts.
- Text zoom, long labels, localization, empty data, and dense content do not break the layout.
- Fixed, sticky, and viewport-height elements tolerate mobile browser chrome and on-screen keyboards.
- Flex and grid children that truncate text can shrink (`min-width: 0`, or `min-w-0` in Tailwind) instead of overflowing.

### Alignment and spacing

- Each relationship has an intentional edge, centerline, or baseline; centering is used where appropriate rather than applied indiscriminately.
- Labels, icons, images, badges, and inputs align on the intended visual axis. Button labels and icon-label groups are optically centered horizontally and vertically within their controls.
- Equivalent controls and repeated components use consistent dimensions, padding, grid lines, and gaps without one- or two-pixel drift from line-height, icon bounds, or intrinsic image whitespace.
- Spacing expresses grouping: items within a component sit closer than distinct components, and larger structural gaps separate groups and sections consistently.
- Section titles have deliberate separation from their content, and adjacent components neither touch accidentally nor create unexplained dead space.
- Alignment and spacing survive wrapping, text zoom, long or localized labels, image loading, and responsive reflow.

### Visual system and craft

- Typography, spacing, color, radii, iconography, imagery, and motion form a coherent hierarchy and use established tokens.
- Token usage matches semantic purpose and permitted scope across applicable states and themes. Verify aliases when necessary; equal current values do not justify substituting a border token for a surface token or a status token for an action token. Respect the project's token model and documented exceptions.
- Equivalent components remain consistent across states.
- Decoration clarifies rather than obscures content or interaction.
- The accent color marks the primary action and the few elements meant to be seen first; accent-colored decoration or a second accent does not compete with it. Details: [color-and-composition.md](color-and-composition.md#review-checks).
- The result feels specific to the product rather than assembled from unrelated template defaults (see [model defaults](designing.md#catch-model-defaults)).
- Refinements preserve established identity unless redesign was in scope.

### Content and trust

- Copy is specific, consistent, and written from the user's perspective.
- Controls, confirmations, errors, and notifications reuse the same action vocabulary.
- Claims, metrics, testimonials, customer marks, and examples are sourced rather than invented.
- Truncation, wrapping, units, dates, numbers, and status language remain understandable.
- Dates, numbers, and currency are formatted for the user's locale with `Intl`; numbers that update in place use tabular figures.

### Performance and implementation risk

- New visual behavior avoids obvious layout shift, avoidable render churn, blocking assets, and excessive animation work.
- New dependencies are justified and compatible with the stack.
- Console errors, failed resources, and hydration problems are blockers when they affect the reviewed flow.
- Transitions name their properties (no `transition: all`) and animate `transform` and `opacity` where possible; large lists are virtualized.

## Severity and verdict

- **Blocker:** prevents task completion, causes data loss, breaks a primary interaction, creates a serious accessibility barrier, or makes the result materially unusable at a supported viewport.
- **Major:** meaningfully harms comprehension, efficiency, consistency, responsiveness, or accessibility but has a workaround.
- **Suggestion:** a supported improvement whose absence does not make the change unsafe or unusable.

Return `needs changes` when any blocker remains. Use judgment for major findings: return `needs changes` when they make the requested outcome incomplete; otherwise return `pass` and list them as non-blocking follow-ups.

A material departure from an applicable design acceptance criterion requires `needs changes`, even when the page works and builds. Tie it to the governing source and observed result. If a required visual criterion cannot be assessed, report the evidence gap and return `needs changes` for that incomplete review; do not invent a visual defect. A scoped source-only review can pass its own checks, but must explicitly leave visual consistency unverified.

## Output contract

Start with exactly one verdict:

`Verdict: pass`

or

`Verdict: needs changes`

Then report blockers first. Each finding must include the observed problem and state or viewport, the violated criterion, evidence (preferably `file:line` plus runtime observation), and a concrete fix. Separate major findings, suggestions, and unavailable evidence. State the scope verified and any remaining limits even when no findings remain.
