---
name: google-ads
description: Audit, explain, and change Google Ads conversion tracking, goals, and reporting for client accounts. Use for conversion actions and goal categories (primary/secondary, custom goals), offline click-conversion uploads and click IDs, value-based bidding inputs, reconciling Google's conversion counts with real bookings or sales, Search vs Performance Max lead attribution, Keyword Planner research, and read-only Google Ads data access through the UI, Scripts Preview, or the API. Not for Google Tag Manager container edits (use gtm-manager) or GA4 work outside its link to Google Ads.
---

# Google Ads

Most Google Ads problems we meet are measurement problems: the wrong actions count, the same outcome counts twice, click IDs get lost before an upload, or Google's numbers are compared with the business's on different dates. Start from what the account actually records, then compare it with first-party truth.

## Before you start

1. **Read the client notes.** `accounts.local.md` beside this file holds each client's customer IDs, conversion actions, people, access route, and open decisions. It is private and git-ignored: never copy its contents into this skill, public examples, PR descriptions, or shared docs. If it is missing, ask which account you are working in.
2. **Confirm the account** from a non-secret label (customer ID and name in the header) before reading numbers. One Google login often reaches several clients' accounts.
3. **Default to read-only.** Changing a conversion action, goal, or bidding target resets or disturbs the learning of every campaign that uses it. Ask before any change, and follow the client's sign-off rule in `accounts.local.md`. Expect agencies and clients to schedule such changes for low-traffic windows.

## Choose the reference

| Task | Read |
| --- | --- |
| Which actions count, goal categories, primary/secondary, custom goals, values for bidding | [references/conversion-goals.md](references/conversion-goals.md) |
| Tags, offline/click-conversion uploads, click IDs, enhanced conversions, deduplication, duplicate purchases, regulated health data | [references/conversion-tracking.md](references/conversion-tracking.md) |
| Launching or reviewing Search campaigns: goal and bid strategy, AI Max, keywords, locations, negatives, Search Partners, budgets, health policy | [references/campaign-setup.md](references/campaign-setup.md) |
| Reconciling Google's numbers, conversion dates, Search vs PMax, calls, valuing conversions | [references/measurement-and-reporting.md](references/measurement-and-reporting.md) |
| Getting data: UI through BrowserSkill, Scripts Preview, REST API, BigQuery, Keyword Planner, Trends | [references/access.md](references/access.md) |
| A full account audit | [references/audit-checklist.md](references/audit-checklist.md) |

## Rules that come up every time

- **Read per-action numbers, not the Conversions column.** It is the sum of every primary action in the goals a campaign uses, so a single number hides overlaps.
- **One outcome, one primary action.** When two primary actions describe the same person at different funnel stages, a campaign bidding on both counts that person twice. That can be intended (funnel bidding with values that reflect each stage) or a bug (two actions for the same stage). Say which.
- **Name actions by service and stage**, with how they are collected, for example `<Service>_<Stage> (<Collection>/<Pipeline>)`. Renaming in place keeps the action ID; code that filters by name breaks at the rename.
- **Compare like with like.** The default columns credit conversions to the click date; bookings and sales happen on the conversion date. Use the `by_conversion_date` metrics when reconciling.
- **Check first-party truth every month.** Track the ratio of Google conversions to real outcomes that carry a click ID; a jump points to a tracking change, not a performance change.
- **Bid on real business stages, not engagement.** Point-scored micro-conversions and blended "quality" values do worse than raw funnel events.
- **Regulated health clients** need neutral action names and payloads, and counsel decides what may be sent. See the health sections in the tracking and campaign references.
- **Keep platform numbers apart.** 40–50 conversions a week is Meta's learning threshold; Google's floor is about 15 in 30 days.
- **Verify a new conversion end to end before calling it done:** source event (app logs or webhook), pipeline (Segment or tag delivery), and Google Ads (the action's recorded conversions, which can take hours to appear).

## Giving advice to an agency or client

Agencies often know bidding better than measurement, and Google reps often check only for duplicate tags. Separate what is a platform fact from what is preference, and state the trade-off rather than a verdict. When you disagree, name the specific claim that is wrong and what the account shows. Draft replies in the user's voice (`my-voice`) and never send them without explicit instruction.

## Related skills

- `gtm-manager` for tag and trigger changes.
- `browser-skill` and `web-computer-use` for UI work; hand sign-in to the user with `bsk request-help`.
- `posthog`, GA4 or BigQuery skills for first-party outcome data.
