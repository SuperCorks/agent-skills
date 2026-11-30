# Meta account audit checklist

Read-only. Record the date range, attribution window and where you saw each number.

## Events and datasets

- [ ] Datasets in the business portfolio, which receive events, and which are someone else's.
- [ ] Each event: sources (browser, server, physical store, CRM), daily volume, what feeds it (tag, CDP mapping, app), value logic, and whether ad sets or audiences use it.
- [ ] Deduplication: same event name and `event_id` on both sides, same definition; Diagnostics alerts.
- [ ] Match quality per event: fbp, fbc, email, phone, zip coverage; latest-click fbc.
- [ ] Event blocking per event and per source; health restrictions on the dataset.
- [ ] Automatic advanced matching fields; old Event Setup Tool rules; unused or duplicate events.
- [ ] Classic Pixel destinations or vendor pixels sending unwanted custom events.

## Ad sets

- [ ] Optimization event per ad set and whether it happens within 7 days of the click.
- [ ] Weekly optimization events per ad set vs about 50; "Learning limited" status.
- [ ] Conversion location (website only vs website and in store vs forms).
- [ ] Attribution setting (click and view windows) and how reported results compare under 1-day click.
- [ ] Advantage+ audience on "retargeting" ad sets; layered targeting; Audience Network.
- [ ] Ads per ad set and creative fatigue.
- [ ] Shared posts between form and website ads.

## Leads

- [ ] Instant Form vs website cost per attended appointment or sale, not per lead.
- [ ] CRM sync per form (email and SMS), backup path, consent checkbox handling.
- [ ] Conversion leads or stage sends by lead ID.

## Compliance and account health

- [ ] Health or other sensitive data in event names, parameters or URLs; pixel on sensitive pages.
- [ ] Landing pages for drug names, personal-attribute wording and before/after images.
- [ ] Admin two-factor authentication, payment method health, ad account limits, disabled accounts in the portfolio.
- [ ] Consent: `ad_storage` required on Meta tags and the pixel fired on the consent event.
