---
name: meta-ads
description: Audit, explain, and change Meta (Facebook and Instagram) ads measurement and setup for client accounts. Use for the Meta Pixel and Conversions API (deduplication, fbp/fbc, match quality), custom vs standard events and event blocking on health-restricted datasets, physical-store/offline events, Lead Ads Instant Forms and their CRM sync, choosing optimization events, learning phase and attribution windows, campaign structure and conversion location, ad account and policy restrictions, and reading Meta data through Events Manager, Ads Manager, or the Marketing API. Not for Google Ads (use google-ads) or tag container edits (use gtm-manager).
---

# Meta Ads

Most Meta problems we meet are signal problems: the wrong event is optimized, browser and server copies of an event never deduplicate, events are silently blocked, or a later outcome is bid on even though Meta only credits 7 days after the click. Start from what Events Manager actually receives and counts, then compare it with first-party truth.

## Before you start

1. **Read the client notes.** `accounts.local.md` beside this file holds each client's dataset (pixel) IDs, ad accounts, business portfolios, events and what feeds them, people, sign-off rules, and open decisions. It is private and git-ignored: never copy it into this skill, public examples, PR descriptions, or shared docs. If it is missing, ask which account you're in.
2. **Confirm the business portfolio, ad account and dataset** from labels in the UI before reading numbers. One login reaches several clients, and Klaviyo, Segment and Meta tabs are often left on another client.
3. **Default to read-only.** Changing an ad set's optimization event, budget materially, or targeting restarts learning; a live ad set's conversion location can't be changed at all. Ask before any change and follow the client's sign-off rule.
4. **Health and other regulated clients** have extra limits on what may be sent and advertised. Read [references/health-and-policy.md](references/health-and-policy.md) first.

## Choose the reference

| Task | Read |
| --- | --- |
| Pixel, Conversions API, deduplication, fbp/fbc, match quality, physical-store events, Segment destinations, verification | [references/events-and-capi.md](references/events-and-capi.md) |
| Health data, custom event blocking, neutral events, consent, ad policy, account and Page restrictions | [references/health-and-policy.md](references/health-and-policy.md) |
| Optimization event, learning, attribution windows, structure, conversion location, launching, budgets, creative volume | [references/campaign-setup.md](references/campaign-setup.md) |
| Instant Forms vs website, lead qualification, Conversion leads, CRM and sheet syncs | [references/lead-ads.md](references/lead-ads.md) |
| Reading results, Events Manager and Ads Manager gotchas, Marketing API, app installs | [references/reporting-and-access.md](references/reporting-and-access.md) |
| A full account audit | [references/audit-checklist.md](references/audit-checklist.md) |

## Rules that come up every time

- **Meta credits conversions within 7 days of the click** (1 day after a view, if view-through is on). Never optimize on a step that usually happens later; report it instead.
- **One ad set, one optimization event, about 50 of them a week.** Fewer leaves the ad set "Learning limited". That 50-a-week figure is Meta's; Google's floor is different.
- **Same event, same ID.** Browser and server copies deduplicate only with the same event name and `event_id`, fired on the same definition.
- **A received event isn't a counted event.** Check event blocking per event and per source before blaming Meta.
- **Plain funnel events beat blended scores.** Weighted or composite "quality" events optimize worse than one real step.
- **Don't invent data** (fake user agents, made-up values) to make an event fit a slot; send it with the right action source instead.

## Giving advice to an agency or client

Agencies and clients often quote rules of thumb that are half right ("consolidation lowers CPM", "view-through is a pixel thing", "standard events are blocked for health", "renaming makes it compliant"). Separate platform facts from preferences and compliance from performance, name the specific claim that is wrong, and leave legal calls to the client's counsel. Draft replies in the user's voice (`my-voice`) and never send them without explicit instruction.

## Related skills

- `google-ads` for the Google side of the same conversions.
- `gtm-manager` for pixel tags and consent triggers in GTM.
- `browser-skill` and `web-computer-use` for Events Manager and Ads Manager; hand sign-in to the user with `bsk request-help`.
