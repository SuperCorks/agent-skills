# Reporting and access

## Reading results

- Custom columns should show only events that count as conversions for that ad set; mixed columns mislead.
- Say which attribution window a number uses; view-through inflates results compared with 1-day or 7-day click.
- Reconcile with first-party data by conversion date, and expect Meta to look smaller in click-based analytics because of in-app browsers and cross-device journeys.
- When volume in Events Manager drops but clicks continue, suspect the setup (blocked events, a broken sender, a reused post) before demand.

## Events Manager

- Datasets → Overview for volume per event; the **Event source** section for per-source daily charts (website, physical store, CRM); Test Events for payload checks (not proof of counting); Diagnostics for deduplication and parameter alerts; Settings → Data restrictions for event blocking and health restrictions.
- An "eligible pixels start measuring conversions on customer devices" notice means Meta is changing on-device measurement; note the date when comparing periods.
- With BrowserSkill, dropdown options may not appear in snapshots; click them with `bsk evaluate` on `[role=option]`.
- Access levels differ: a teammate may see Diagnostics or dataset settings you can't. Confirm what each person sees before contradicting them.

## Marketing API (Insights)

- Use a system-user token with `appsecret_proof`. Read insights with `use_unified_attribution_setting=true` and `action_report_time=conversion` when comparing with outcome dates; request `level=adset` with daily breakdowns.
- Custom events come back as one combined `offsite_conversion.fb_pixel_custom` total. For per-event counts, read campaign `cost_per_result`, the ad set's `promoted_object`, or create custom conversions on the events.
- Ignore combined duplicate action types (`omni_*`, `*_add_meta_leads`) when summing.
- Retry on 429 and empty 5xx responses.
- Create a custom conversion on a custom event so ads can optimize and report on it by name.

## App install attribution

- Needs the Meta SDK or a mobile measurement partner (AppsFlyer, Adjust), Apple's App Tracking Transparency prompt, and the web pixel or CAPI for web steps.
- Update the privacy policy, App Store privacy label and Play Data safety / advertising ID declarations in the same release that adds tracking; remove promises such as "not used for advertising".
- Never send health, fitness or third-party API data (HealthKit, Health Connect, Strava) to ad platforms.
- Web tracking in some jurisdictions (for example Quebec Law 25) needs prior consent.

## Purchases on another platform

- When purchases happen on a third-party site (ticketing, marketplaces), you need that vendor's purchase feed or pixel access; plan the data-sharing agreement early.
