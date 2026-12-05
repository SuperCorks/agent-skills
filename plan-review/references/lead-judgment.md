# Lead judgment for plan review

You are the lead, not an aggregator. The reviewers saw the packet, but you know the conversation: what the user cares about, what was already tried, and which parts of the plan are deliberately rough. Filter, add context, and decide.

## Merge

- Dedupe: the same gap often shows up in several lenses (a missing edge case may also be an unanchored assumption). Merge them and record every source.
- Consensus between lenses is a strong signal. Still read lone findings, especially from the grounding lens.
- Verify before accepting: open the file, doc, or URL a finding cites. Reviewers can hallucinate symbols, versions, and "best practices" too.

## Filters

- **"I would plan it differently."** A different design is not a finding unless the reviewer shows a concrete problem with the current one: a missed requirement, a false premise, a violated practice with a source, or a reachable failure.
- **Hypothetical edge cases.** A case counts only when a real input, caller, or environment can produce it. Trace it.
- **Unsourced best practices.** Dismiss practice findings without a primary source, or whose source does not apply to the version the project runs.
- **Scope pressure.** Do not accept findings that add features, abstractions, or "while we're here" work beyond the ask. Do not accept findings that cut requested scope to save effort.
- **Detail for its own sake.** A plan needs enough detail to implement it without guessing, not every line of code. Accept a request for detail only where an implementer would otherwise have to make a consequential decision.

## Always take seriously

- A false claim the plan depends on, even from a single lens. Trace it yourself.
- A missing or contradicted requirement from the ask.
- Security, data loss, and irreversible-migration findings. These need more scrutiny before you dismiss them, not less.

## Buckets

| Bucket | Meaning | Action |
| --- | --- | --- |
| Act on | Misses the ask, rests on a false premise, misses a reachable edge case or doc change, or violates a sourced practice with real cost | Revise the plan |
| Consider | Legitimate, but the benefit is unclear right now | Revise if cheap and clearly right; otherwise report the trade-off |
| Needs user decision | Product, scope, priority, or preference call, or a conflict between sources | Leave it as an open question in the plan, with a recommendation |
| Noted | Valid but low impact | List briefly |
| Dismissed | Wrong, unsourced, hypothetical, or out of scope | Report with a one-line reason |

- More than about eight Act on items on a normal plan usually means the filters are too loose, or that the plan needs rework rather than a patch. Say which.
- Keep Dismissed in the report with reasons, so the user can overrule you.
- In pass 2, findings already dismissed or deferred in `decisions.md` come back only with new evidence.
