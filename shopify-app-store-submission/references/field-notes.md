# Field notes

## Two apps through review, Aug–Oct 2026

Two public apps from one partner organization, both with limited visibility. Both were approved, and both were paused under requirement 2.1.1 first, because the reviewer couldn't make the app do its job without help.

| | Submitted | Paused (2.1.1) | Resubmitted | Approved | Total |
|---|---|---|---|---|---|
| App A: backend integration | Aug 25 | ~Aug 31, Sep 15 | Sep 4, Oct 6 | Oct 16 | ~7 weeks |
| App B: Functions discount | Aug 30 | Sep 8 | Oct 2 | Oct 13 | ~6 weeks |

Each review round took Shopify about 6–11 days. The days between rounds were ours.

### App A: multi-store backend integration

The app syncs catalog and orders between a group of unrelated merchant stores and a custom back office. An existing custom app couldn't be installed on a second store, so a new public app was created to serve all stores through their own OAuth grants.

1. **First pause: install blocked.** The backend accepted OAuth only from known shop domains. The reviewer's temporary store got `{"error":"Shopify installation is not available."}` after consent. Our own test store had hit the same block a week earlier, and the fix still wasn't made before submitting. Fix: any valid `*.myshopify.com` can start OAuth, and operations stay limited to configured stores.
2. **Second pause: nothing to test.** An unlinked store saw only a "connection is active" page. The reviewer uninstalled after 26 minutes, and Shopify asked for "independent testing via a dedicated sandbox environment, eliminating the need for developer intervention". The submitted screencast had been a narrated render of screenshots, not a real install, which probably didn't help. Fix: an in-app demo mode that publishes a sample product to the reviewer's store and shows a test order arriving. It uses the existing scopes and is cleared on uninstall.
3. **The pause email went unread for two weeks** because the scheduled inbox check had been paused.
4. **Found while preparing the second fix:** the app showed a terms page before OAuth (2.3.2) and wasn't embedded (2.2.x). The original self-review and requirements confirmation hadn't caught either. Shipping the fix to the production app then surfaced `403: Non-expiring access tokens are no longer accepted`; the dev app had still accepted them.
5. **Resubmission was blocked** by a read-only "Online Store" capability requiring theme app extensions, which the app doesn't use. Partner Support removed it after about four days. The Google Drive screencast link that had been accepted in August was rejected by then and had to be replaced.

### App B: Shopify Functions tiered discount

The app applies quantity-tier discounts for a custom product builder. It had to be public because Functions from a custom app activate only on Shopify Plus, and the store wasn't on Plus. We found no way to ship it as a Functions-only public app, so it got a small embedded app home.

1. **Submit was blocked for days** by two pending automated checks: the latest App Bridge script and session-token authentication. Authentication worked. The likely cause was the agent's browser (Comet with ad and privacy blocking on) suppressing Shopify's telemetry, combined with leaving the embedded app within seconds. The checks cleared after a session in a clean Chrome profile, staying in the app for a few minutes, with the telemetry requests confirmed in the network log.
2. **Pause: the discount didn't apply.** The reviewer's 21-second video showed an active 10%-off tier and a 12-item cart with no discount. The Function only discounted products with a specific tag and a line-item property that only the custom builder sets, and the testing instructions wrongly called that property a "cart attribute". The first fix (better instructions plus a test-link helper) was judged likely to fail again. The final fix added a "Which products qualify?" setting, with new discounts defaulting to all products in the cart.
3. **The fix PR sat for three weeks** and fell 51 commits behind main before anyone picked it up.
4. **The settings extension needed its own `shopify app deploy`.** The active app version was still the one from the first submission, so text changes made in the meantime had never shipped.
5. **A known bug reached production.** Dev testing before resubmission showed a second saving didn't stack with the quantity tier. It was deferred, and the claim was removed from the testing instructions. It was still present at the production cutover after approval ($225 instead of $202.50 on a 25-item test cart) and was fixed the same day. The listing had promised that combination before the fix.

## App C: a visual editor that hid its Save button, December 2026

Merchants use this embedded app to edit a product widget: its copy, its layout, and which variants it offers. In a team demo, typing new copy changed nothing in the preview, and the save button was hard to find.

1. **The cause was the design.** The preview showed only the last saved version, and the one Save button sat at the bottom of a long form. Leaving through the app's own back link dropped the edit without asking. A second settings page had the same buried button.
2. **The fix:** each edit is posted to the preview frame as it's made, and both pages share one `<ui-save-bar>` helper that compares the form with the last saved values. We chose it over `data-save-bar` because the variant choices aren't form fields.
3. **What the save bar broke:** a period switch on a chart in the same page was made of links, which the bar held. It now uses buttons. A link to choose a paid plan, shown when a save is refused for billing, opens in a new tab while there are unsaved changes.
4. **What the preview needed:** the full list of variants, so that ticking one shows it without a reload. Draft handling moved out of the public widget into the preview page, which ignores messages from other sites and other frames.
5. **Left over:** the reviewer instructions still worked but didn't mention the save bar, and the listing was locked for edits at the time. Video scenes that showed saving needed re-recording.

Checked in Shopify admin on a development store: the in-app link, Shopify's menu, Back, and a reload all kept the edit. Discard restored the form and the preview. A refused save kept the edit. After saving, the sample page that serves the live widget showed the new copy.

## Recording the screencast

An agent failed seven times to record the screencast alone. The causes were the macOS screen-recording permission prompt covering the video, password-manager pop-ups blocking browser automation, Loom resetting after a pause, Loom's stop button and window picker getting stuck, and a stray cursor left on screen. What worked: the person ran Loom, the agent drove the browser through native computer use, and the agent called out the trim times. One retake was needed. Plan for a human to hold the recorder.
