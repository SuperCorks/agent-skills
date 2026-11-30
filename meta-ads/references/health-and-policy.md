# Health data, event blocking and policy

Meta doesn't sign HIPAA business associate agreements, and its business tools terms forbid sending health information. Counsel decides what a client may send; we advise on what works and flag risks.

## What restricted datasets do

- Meta classifies some domains and datasets as health (or other sensitive categories) and restricts them: standard events can be limited for optimization, some data is filtered, and the dataset may show a restriction such as "core setup" or tiered full blocking of web actions.
- Ad sets can still optimize on **neutrally named custom events sent server-side**. Clients have run this way for long periods with high match quality.
- Switching to standard events doesn't restore optimization on a restricted dataset. Keep custom events with neutral names.

## Neutral events

- Name events so they don't reveal the condition or service: "Brand_Target", "conversion one" or "brand_e1"-style names, not "Menopause_Consult_Booked".
- A neutral name doesn't make the data safe: if the event itself reveals that a person booked care, it may still be health information. Record counsel's decision and date.
- Allowlist the fields sent; never send free text, service names or notes.
- Prefer server-side sends; keep the browser pixel off health pages (or limited to PageView where counsel allows), and avoid embedded social widgets on them.
- Use a static value when the real amount would reveal what was bought.
- Turn **automatic advanced matching** off or limit it to the fields counsel approves (date of birth and gender are the usual concerns).
- Lead Ads forms put the person's name and contact details into Meta directly; whether that is acceptable is a compliance call. Sending back only a neutral stage by lead ID is the usual compromise.

## Custom event blocking

- Every new custom event name stays **blocked until someone confirms it**: Events Manager → dataset → Settings → Data restrictions → Manage event blocking → Review → tick the event(s) → Next → "Confirm the custom event" → Confirm. The terms acknowledgment reappears each time the review opens. It isn't in Diagnostics.
- Blocking is **per event and per source**: an event confirmed for Website can still be blocked for Offline.
- A blocked event still shows "Processed" in Test Events and returns `events_received: 1` from the API, but never appears in the Event source charts or counts. When a CDP shows 14 sent and Meta shows 3, check blocking before calling it a Meta bug.
- An event that no ad set or audience uses can be disabled without resetting learning. Events can't be deleted; they drop off the list after about 28 days without activity.

## Consent

- In GTM, require `ad_storage` consent on every Meta tag (base pixel and conversion events).
- Fire the base pixel on the consent platform's consent event as well as All Pages: a tag blocked by consent on load doesn't fire again by itself, so first-visit accepters are otherwise missed.
- Fire form events from dataLayer events that carry no form values, sequenced after the base tag.
- Test both paths: decline (no `facebook.com/tr` requests) and accept, clearing the consent cookie between runs.
- When importing GTM JSON, choose **Merge**, never the default Overwrite, or existing consent tags are deleted.

## Ad policy for health and wellness

- Personal-attribute wording ("Are you struggling with...", "your hormones") and before/after images get ads rejected. Body or symptom angles work better framed generally (energy, sleep, focus).
- Prescription drug names (for example GLP-1s) anywhere on the landing page can get ads or the Page flagged: Meta reviews the whole page, including collapsed FAQs.
- Meta has no blanket ban on testimonials; the limits are personal attributes and outcome claims. Some clients ban them by their own policy.
- Asking only happy customers for reviews (review gating) breaks platform review policies.

## Accounts, Pages and portfolios

- Meta can disable ad accounts without a clear reason, at any spend; appeals often fail. A Page whose ads were flagged can be blocked from advertising in any ad account.
- New business portfolios start with a small ad-account limit that grows with spend and payment history; closed accounts may still count toward it. Disabled accounts can cap the portfolio.
- Missing two-factor authentication on admins and failed payments trigger restrictions.
- Running duplicate Pages to get around a ban can be treated as evading enforcement. Prefer the client's existing account and Page with history, with the agency's portfolio added as a partner.
- Health advertisers can't target or retarget on health conditions; detailed targeting options that imply them are removed.
