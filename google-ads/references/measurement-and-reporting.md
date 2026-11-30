# Measurement and reporting

How to read Google's numbers and tie them to real outcomes.

## Reading the account

- **Conversions** = the sum of every primary action in the goals the campaign uses. Break it down by `segments.conversion_action_name` before quoting it.
- **All conv.** includes secondary actions.
- **Click date vs conversion date:** standard metrics credit a conversion to the date of the ad click. For month-by-month comparison with bookings or sales, use `metrics.all_conversions_by_conversion_date` / `conversions_by_conversion_date`.
- **Fractional conversions** come from data-driven attribution or consent-mode modeling, not a bug.
- Expect lag: uploads appear hours later, and outcomes like sales trail clicks by days or weeks. Use a long click-through window (up to 90 days) for slow offline outcomes, and exclude $0 and repeat orders from what you upload as a purchase.
- Include removed and paused campaigns when reporting past spend; filtering out `REMOVED` hides money that was spent. Look for unknown campaigns spending with no site traffic.

## First-party truth

- Keep a monthly ratio: Google conversions for an action ÷ real outcomes that carry a Google click ID. A step change after a configuration change means the tracking changed.
- Compare website conversions with server records, not just analytics: analytics loses blocked browsers (one client's GA4 recorded about 91% of real checkouts).
- Join outcome records on phone or email (name as a fallback), counting people at first contact rather than raw events. Drop test and recruitment traffic, and filter by hostname when a GA4 stream carries another brand's traffic.

## Calls

- Google counts an uploaded call only when the call-tracking tool kept the click ID. Track two numbers: the share of ad calls with a click ID (healthy is mid-90s percent) and Google's call conversions by conversion date against the tool's tagged calls.
- Many leads call before they book; a booking-only analysis can miss most of them.
- Calls that lose their click ID cannot be recovered later.

## Search vs Performance Max for a lead

- `gad_campaignid` on landing URLs is added by Google and can differ from the real campaign ID, especially for PMax (one PMax campaign can appear under several URL IDs). Don't classify by URL ID alone.
- Prove the mapping by matching gclids against `click_view` (query one day at a time with `segments.date = 'YYYY-MM-DD'`; it only keeps about 90 days). Keep an alias map from URL ID to real campaign and apply it to older leads.
- Report outcomes by payer or customer mix as well as channel; PMax and Search can bring very different customers.

## Valuing a conversion

To set or review an action's value from outcomes:

- Value per conversion ≈ (customers ÷ Google's own conversion count for that action) × lifetime profit per customer.
- Bracket attribution uncertainty with two credit rules (only customers whose logged source is the conversion method vs every customer who made a counted conversion) and use the midpoint as the best estimate. Give conversions you can't trace the traced rate.
- Put the estimate in formulas from the inputs, never typed-in judgment values, and record when the value changed in the account.

## Attribution caveats

- Last-touch and session-based attribution give different answers; state which you used.
- Exclude known outage windows (tracking breaks, booking-system outages) from rates.
- Offline uploads that use the first-touch click under-credit Google for guests who came from another channel first.
