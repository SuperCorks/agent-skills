# Events, Pixel and Conversions API

## Sources of events

- **Pixel (browser):** fires in the page. Loses blocked browsers, consent refusals and in-app browser oddities, but carries the browser signals Meta matches on (`_fbp`, `_fbc`, user agent, IP).
- **Conversions API (server):** sent from your server or a CDP (Segment, Freshpaint, Stape). Survives blockers and can carry outcomes the browser never sees (completed appointments, in-store sales, CRM stages).
- **Action source** says where the conversion happened: `website`, `physical_store`, `system_generated`, `app`, and so on. It decides which ad sets can get credit (see conversion location in campaign-setup.md).
- **Datasets** are the pixel's newer name: one dataset can receive website, offline and CRM events.

## Deduplication

- Meta deduplicates a browser and a server copy of the same event when both have the **same event name and `event_id`**. The two copies must also fire on the **same definition**: a ViewContent fired on page load in the browser and on first click on the server can never deduplicate.
- Use a stable business key as `event_id` (order ID, appointment ID) or the CDP's message ID shared by both sides.
- Don't rely on Meta to deduplicate repeated server sends. Booking platforms re-deliver webhooks; deduplicate upstream (fixed message IDs, stored keys).
- A good deduplication score can hide empty match fields. Check coverage of fbp, fbc, email and phone separately.

## fbp, fbc and click IDs

- `_fbp` (browser ID) always covers more events than `fbc` (click ID); a gap is normal.
- Read fbp/fbc when the event is sent, not once at page render, and fall back to the live `_fbp`/`_fbc` cookies.
- Send the **latest** Meta click, not a 90-day first-touch value. A first-touch cookie hides new clicks.
- `fbc` can be rebuilt server-side from `fbclid` and the time the click was first seen (`fb.1.<ms>.<fbclid>`), so a pixel isn't required to capture it.
- `fbc` contains the click time, which lets you measure how many conversions land inside the 7-day window.

## Match quality (customer information)

- Hash and send what you legitimately have: email, phone, first and last name, zip (5-digit US), external ID. Event Match Quality (EMQ) in Events Manager shows coverage per parameter.
- Send zip only when it's valid, and only to the Meta mappings, not to every CDP destination.
- A landing event (ViewContent) can't carry email or phone; an "Update recommended" flag asking for them on that event is expected.
- Don't merge several people into one user record (for example clients without email sharing one profile): their events then carry each other's click IDs.
- Events Manager may suggest a Facebook login ID; that requires Facebook Login on the site.
- **Website events need a user agent.** Phone or staff bookings have no browser, so send them as `physical_store` (or another non-web source) rather than inventing a user agent. Fake browser data is false data and hurts matching.

## Physical-store and offline events

- Send in-store sales and staff bookings as `physical_store` events with tight rules (exact service or product names, value > 0 where relevant).
- Events Manager → the dataset's **Event source** section shows one daily chart per source, ending yesterday. "Sampled activities" is a sample; a missing source there proves nothing. The breakdown dropdown has no action-source option.
- Physical-store charts count every event you send, not the ones credited to ads; high volume there is expected. Don't filter uploads down to ad-driven sales.
- Dates can appear shifted by the ad account's time zone (for example a day earlier than UTC).
- Offline events only become results for ad sets whose conversion location includes in-store (see campaign-setup.md).

## ViewContent and landing coverage

- Fire ViewContent on landing, not on the first click: only about half of ad sessions click anything.
- Remove old no-code Event Setup Tool rules; they inflate pixel-only events and break deduplication.

## Segment Facebook Conversions API destinations

- Triggers have no OR and no regex: use one mapping per branch with the same event name, or send a dedicated event from the app.
- Mapping names are cut at about 45 characters.
- Edit mappings through the Segment Public API (`/destinations/{id}/subscriptions` with `application/vnd.segment.v1alpha+json`, about 5 writes a minute). Back up before and diff after. UI edits driven through a browser agent have failed to persist.
- Disable a mapping instead of deleting it, so it can be restored.
- A classic (device-mode) Facebook Pixel destination without mappings sends **every** track event as a custom event, which Meta then blocks or which pollutes the dataset. Add a destination filter. Device-mode settings are cached on the CDN for up to 3 hours.

## Vendor and app pixels

- On Shopify, vendor pixels often run as Customer events custom pixels; list them and their owners before debugging counts.
- A new vendor pixel added to a live theme can coincide with measurement breaks elsewhere; check the deploy timeline.

## Verifying without polluting data

- Test Events shows events "Processed" even when they are blocked from counting (see health-and-policy.md). Use it for payload checks, not for proof that events count.
- For end-to-end checks on a live site, run a headless browser that reads the outgoing requests and aborts them: route the CDP endpoint to capture and abort, and abort every `*.facebook.com` request. Aborted calls are retried, so deduplicate captured events by message ID.
- Run a real test conversion before launching an ad set on a new event: Meta only lets you optimize on an event the dataset has already received.
- Watch daily event volume per dataset; a drop while clicks continue means the setup broke, not demand.
