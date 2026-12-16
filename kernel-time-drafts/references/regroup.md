## Regroup an existing day

The offline helper [scripts/regroup.py](../scripts/regroup.py) plans grouping from a complete current draft snapshot. It makes no API calls and needs no credentials:

```bash
python3 scripts/regroup.py /private/path/before.json \
  --date 2026-10-24 --out /private/path/plan.json
```

It groups active entries on the selected local date, retains one entry per group, plans soft removal of the redundant fragments, and computes totals and approximate placement. The retained entry's work note joins the fragments' own notes; the grouping disclosure (fragment count, minimum applied, approximate placement) and the fragments' previous draft notes go in its draft note. An operation with `needsWorkNote: true` has no work note to keep: write a client-facing one before applying. Review its intervals before applying. It does not estimate missing work. For a draft made under an [agent time policy](agent-time.md), pass the policy's `minimumMinutes` with `--minimum` (1 when it is 0) so its blocks aren't raised to 15 minutes.

Apply through Kernel's live public API:

- Recheck the snapshot before the first write; regenerate the plan if state changed.
- Patch each retained entry before removing its siblings so its task remains referenced. Keep the existing draft and review link.
- Mutate sequentially using the aggregate version returned by the previous operation. Persist each exact request body and unique Idempotency-Key before sending; reuse them only for an identical uncertain retry. On conflict, reread and reconcile.
- Save progress. If interrupted, reconcile current entries with the plan before resuming; never assume earlier writes failed. Stop on persistent errors and report what landed and what remains. Do not discard the draft as recovery.

Read the final aggregate, then verify against the original snapshot and the exact applied plan:

```bash
python3 scripts/regroup.py /private/path/before.json \
  --date 2026-10-24 --verify /private/path/after.json --plan /private/path/plan.json
```

The check covers untouched dates, task definitions (including their staged link snapshots), retained entry identity and billing, planned removals, minimum duration, and computed totals. Return the [review link](../SKILL.md#review-link) built from the API's actual `reviewUrl`, with a short account of the affected dates, block count, minimum, total changes, staged sources, and association gaps. Acceptance stays with the user.
