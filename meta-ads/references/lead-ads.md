# Lead Ads (Instant Forms)

## Instant Forms vs website forms

- Instant Forms cost far less per lead but often about the same per real customer: many leads never book or no-show. Judge both routes on cost per attended appointment or sale, not cost per lead.
- They collect contact details inside Meta. For regulated clients that is a compliance question (see health-and-policy.md).
- At low budgets, Instant Form and website ad sets for the same offer cannibalize each other; at scale they can coexist. A 50/50 split is a test, not a structure.
- Lead Form campaigns return an empty `cost_per_result` in some API reads; compute cost per lead yourself.
- Hiring or other forms in the same ad account inflate "Leads" totals; filter by campaign.

## Qualifying leads

- Meta counts the lead when the form is submitted. A booking made afterwards (for example a Calendly embed on the thank-you screen) sends nothing back, so the ad set keeps optimizing on form fills.
- Fix it with **Conversion leads**: send lead stages (qualified, booked, attended) back by lead ID from the CRM, then optimize on the stage.
- Fast follow-up filters junk: text within a minute asking for a YES reply, or an immediate short confirmation call, and send the verified stage back.
- Add UTMs to scheduler links used from forms so bookings can be tied back.

## CRM and sheet syncs

- Each new form needs its CRM sync set up, not just the first one. Native Facebook-to-Klaviyo sync must be subscribed to email **and** SMS or SMS is skipped, and it can miss leads; keep a second path (Zapier) for coverage.
- Some CRMs have no lead-ad import (their Meta integration only pushes audiences out); use Zapier or the Leads API.
- A lead-ad connection needs a Page admin with leads access to authorize it, a custom disclaimer with a consent checkbox, and a check that the checkbox answer reaches the CRM (Meta returns it as a separate field). Don't record SMS consent nobody gave.
- Sheets fed by Zapier write by column position: inserting columns breaks them.
- Apps Script `Range.sort()` skips filtered rows and can wipe ARRAYFORMULA anchors; remove filters before sorting and lock only when a sort is needed.
- When flagging which leads booked, match on every profile that shares the lead's email or phone, and expect family members sharing a phone to match each other's appointments.

## In-app browsers

- Ads open in the Facebook and Instagram in-app browsers. Test forms there: iOS autofill in that browser has crashed formatted phone fields on a large share of sessions.
- A click in the in-app browser followed by a purchase in Safari can't be joined, so click-based reports undercount Meta.
