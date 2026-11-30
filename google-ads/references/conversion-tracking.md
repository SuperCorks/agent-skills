# Conversion tracking

How conversions reach Google Ads, and where they get lost or doubled.

## Sources of conversions

- **Website tag** (gtag.js or a GTM Google Ads conversion tag): fires in the browser and uses the most recent click stored in Google's cookies (`_gcl_aw`, `_gcl_gb`). Best for online bookings and checkouts.
- **GA4 import:** a GA4 key event imported as an action. Convenient, but it inherits GA4's gaps (blocked browsers, consent) and should usually be secondary when a native tag measures the same thing.
- **Offline click-conversion upload** (Google Ads API, Data Manager, or a Segment destination): sends an outcome that happens later (a completed appointment, a sale) with the click ID saved earlier. Best for outcomes the browser never sees.
- **Calls:** call extensions and call-from-website actions, or uploads from a call-tracking tool.
- **Shopify Google & YouTube app:** installs its own tag and purchase action. Check for a second purchase action from another app before assuming one tag setup.

## Click IDs

- `gclid` (web), `gbraid` (iOS app-to-web), `wbraid` (iOS web-to-web). Save all three, plus `gad_campaignid` and `gad_source` when present.
- **Save the latest Google click, not only the first.** A guest who first arrives from another channel and later clicks a Google ad is credited to that ad only if the upload carries the later click. A common bug: every page load overwrites "last touch" even when the URL has no campaign data, which erases the Google click before the booking. Only overwrite last touch when the new visit carries campaign data.
- Link decoration between domains often forwards `gclid` but drops `gbraid`/`wbraid`.
- **Script-delay plugins** (NitroPack "delay JS", WP Rocket and similar) hold tracking scripts until the first scroll or tap. A visitor who taps straight through leaves before the script runs, so the click ID is never saved. Exclude any script that records the landing page from delay, and verify with a headless browser that does not interact: the tracking request should start on load.
- Pass click and campaign IDs into third-party schedulers (Calendly `data-url` UTM parameters, hidden form fields) so their exports can be tied back to a click and later uploaded.
- When logging click IDs for analysis, hash them (SHA-256) on both sides instead of storing raw values.

## Offline uploads (Click Conversion)

Fields that matter (Segment "Google Ads Conversions" destination, Click Conversion V2 action; the Google Ads API uses the same concepts):

- `conversion_action` (ID), `conversion_timestamp` (with timezone; must be after the click).
- `gclid` / `gbraid` / `wbraid`.
- `email_address`, `phone_number` (E.164): Segment hashes them. Sending them on every upload lets enhanced conversions for leads match conversions that carry no click ID. Turn on enhanced conversions for leads in the account.
- `order_id`: Google accepts one conversion per order ID per action, so map a stable ID (order ID, appointment ID) to deduplicate retries and re-delivered webhooks. Also deduplicate at the source (for example a fixed Segment `messageId` per appointment).
- `value` and `currency`, unless the action's static value is meant to apply.
- Session attributes (`gad_source`, `gad_campaignid`, landing page referrer) can improve matching.

Segment-specific:
- Triggers have no OR and no regex: use one mapping per branch, or send a dedicated event from the app.
- Mapping names are cut at about 45 characters.
- Mappings can be created and edited through the Public API (`/destinations/{id}/subscriptions`, v1alpha media type), which is more reliable than the mapping UI. Back up subscriptions before changing them and diff afterwards.
- A Google action can be fed by more than one Segment source (for example bookings from the web source and sales from the server source). Check every source before claiming an action has one feed.

## Duplicates and over-counting

- **Two actions for the same outcome**, both primary, double count without any duplicate tag. A Google rep checking "no duplicate tags" will not catch this.
- **Count setting:** a booking action set to "Every" can over-count; check its trigger doesn't also match other services' checkouts.
- **Shopify:** look at Settings → Customer events for custom pixels. A third-party pixel loading another GTM container or a server-side (Stape) container can send a second purchase next to the Google & YouTube app's.
- **Vendor GTM containers:** list every container on the site and who owns it before changing tags.
- **Measurement Protocol from platforms** (for example a booking platform sending server-side GA4 events) creates fake users and "(not set)" sessions, and can be imported into Google Ads by mistake.

## Regulated health clients

Google and Meta don't sign HIPAA business associate agreements, so anything sent to them must not reveal health information. The client's counsel decides what is allowed; we advise on what works for bidding.

- Use **neutral action names** ("conversion 11", not "Menopause consult booked") and neutral event payloads with an allowlist of fields. This overrides the `<Service>_<Stage>` naming convention.
- A vague name doesn't make an event safe if the event itself reveals that someone booked care. Some clients' counsel treats a booking as health information; others clear booking and payment sends. Record the decision and its date.
- Contact fields for enhanced conversions (hashed email, phone) may be off-limits. Plan bidding around click IDs only, and expect lower match rates.
- Seeing aggregated numbers in the ad platform is different from sending data to it: viewing is rarely the risk, sending is.
- A static value can be used to avoid revealing what someone bought.
- Server-side sends are easier to control than browser pixels.
- Remarketing and audience lists are restricted for health advertisers under Google's personalized advertising policy.

## Upload pipelines that drift

- Code or tools that provision accounts and campaigns drift from manual edits in the UI. Uploads to a removed action fail silently, and the code keeps "working".
- Add a daily alert on upload volume per action, and check the account's offline-upload diagnostics after any change to actions.
- Some clients' systems can't support enhanced conversions at all (patients in a spreadsheet, no CRM). Find out early.

## Consent

Under Consent Mode v2 with default "denied", a tag blocked on page load does not fire again by itself when consent is granted. Trigger tags on the consent platform's consent event as well as page load, and set the required consent type (`ad_storage`).

## Verifying a new conversion

1. Source: confirm the app or tag emits the event once per outcome (logs, webhook handler, Tag Assistant).
2. Pipeline: confirm delivery (Segment destination delivery overview or event delivery, Tag Assistant for tags).
3. Google Ads: confirm the action records conversions (Goals → Conversions → Summary, the action's row). Uploads can take several hours to appear; diagnostics on the action show match-rate and upload errors.
