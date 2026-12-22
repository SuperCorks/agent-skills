---
name: shopify-app-store-submission
description: Get a public Shopify app through Shopify App Store review on the first or second try. Covers choosing public vs custom distribution, building so a reviewer can test alone on a throwaway store, designing admin editors with Shopify's save bar and a live preview, proving it the way the reviewer will, clearing the listing and automated checks, recording the screencast, and handling a paused review. Use when building, designing, submitting, resubmitting, or fixing a Shopify app for the App Store (including unlisted or limited-visibility apps), when a review is paused or rejected (for example under requirement 2.1.1), when "Submit for review" or "Submit fixes" is disabled, or before choosing a Shopify app's distribution; not for theme work, store admin tasks, or private custom apps that never go to review.
---

# Shopify App Store Submission

A Shopify reviewer installs the app on a temporary development store, follows the testing instructions word for word, and pauses the review the moment something doesn't work without help. Each review round takes Shopify one to two weeks, and the reason for a pause arrives only by email. Most of the time lost getting an app approved is on the developer's side: things the reviewer couldn't do, unread pause emails, and fixes left waiting. This skill front-loads those checks.

The rules below come from taking two apps through review in Aug–Oct 2026, and from fixing a third app's editor in December 2026 (see [field notes](references/field-notes.md)). A requirement number means the rule is on Shopify's [App Store requirements](https://shopify.dev/docs/apps/launch/shopify-app-store/app-store-requirements) page (checked December 2026). Everything marked *observed* came from the Partner Dashboard, Shopify admin, Shopify's error messages, or reviewer emails, and isn't written down in the docs. Shopify changes both often: re-check a rule before relying on it, and when the page and this skill disagree, the page wins.

## 1. Choose the distribution before building

- **Custom distribution** serves one store or one Plus organization and needs no review. It can't be shared across unrelated stores. *Observed:* activating a Function from a custom app failed with "Shop must be on a Shopify Plus plan to activate functions from a custom app".
- **Public distribution** is the only way to share one app across several unrelated stores, or to run Functions on non-Plus stores. *Observed:* it goes through the full App Store review even with limited visibility (unlisted, reachable by direct link only).
- [Distribution](https://shopify.dev/docs/apps/launch/distribution) can't be changed after you select it, so decide before configuring the app. Public distribution needs App Store registration, a one-time fee per partner account.
- Create the app in the partner organization that should own it long term. *Observed:* moving an app between organizations needs Shopify Support.
- *Observed:* before approval, a public app installs only on development stores. Test on development stores in the same organization, and expect merchant stores to show "This app is under review".

## 2. Build for a reviewer who has no help

- **Any store can install it.** Let every valid `*.myshopify.com` domain start OAuth. Gate real operations by your own configuration after install, never the install itself. Reviewers use a fresh store, so an allowlist of known shops fails review as a critical error (2.1.1).
- **OAuth comes first.** Authenticate immediately on install, before any page of yours, including terms or onboarding (requirement 2.3.2). Show terms after OAuth, inside the app.
- **Embedded, with the latest App Bridge and session tokens** (2.2, 2.2.3, 1.1.1). Payment apps are the exception (5.2.5). *Observed:* we found no way to ship a Functions-only public app without an app home, so plan a small embedded one even for backend or Functions apps.
- **Something to test.** If the app's value depends on an account, a linked store, or your own back office, build a self-serve demo or sandbox mode the reviewer can complete alone. Testing instructions must work without external authentication (4.5.4, 4.5.5). *Observed:* a page saying "your connection is active" was paused under 2.1.1, with the reviewer asking for "independent testing via a dedicated sandbox environment, eliminating the need for developer intervention". Keep demo data separate from production, and clear it on uninstall and on `shop/redact`.
- **Defaults that work with any product.** If eligibility depends on tags, line-item properties, or metafields that only your own storefront sets, the reviewer's cart won't qualify. Make the default path work with an ordinary product added to an ordinary cart, and keep the stricter mode opt-in.
- **Production-grade auth.** Public apps must use expiring offline access tokens (3.1.2). *Observed:* a dev app still accepted non-expiring tokens while the production app rejected them with a 403, so test on the production app.
- **Mandatory compliance webhooks** (5.2.4: `customers/data_request`, `customers/redact`, `shop/redact`) with HMAC verification. Request the narrowest scopes. Protected customer data needs its own request, and adding scopes or protected data later can trigger another review.

### Design the pages merchants edit

Merchants expect an editor inside Shopify admin to save and preview the way Shopify's own pages do. The numbers here are [Built for Shopify](https://shopify.dev/docs/apps/launch/built-for-shopify/requirements) requirements (checked December 2026). The App Store requirements don't ask for a save bar or a live preview, but build both from the start: a reviewer has to find Save without help too.

- **Save with Shopify's save bar, not your own button** (4.1.5). A Save button at the bottom of a long form gets missed. The bar appears with the first unsaved change, and the merchant has to save or discard before leaving. Use it on every page that edits something, and remove the page's own Save button.
- **Pick one [save bar API](https://shopify.dev/docs/api/app-home/latest/apis/user-interface-and-interactions/save-bar-api) per form.**
  - `data-save-bar` on the `<form>` suits plain fields. It ignores values your code sets.
  - `<ui-save-bar>` with `show()` and `hide()` suits editors with presets, reset buttons, or choices that aren't form fields. After every change, including changes made by code, compare the form with the last saved values: show the bar if they differ, hide it if they match.
- **Never lose an edit.** Discard restores the form and the preview. A failed save keeps the bar and the edits, and shows an error that stays on screen, next to the field when it's about one field (4.2.4). Keep the bar up while a save is running, and keep anything typed during it as unsaved.
- **Plan navigation around the bar.**
  - Links are held while it's up (*observed:* including links that only switch something on the page), so make in-page switches buttons.
  - Before your code navigates, wait for `shopify.saveBar.leaveConfirmation()`. If the navigation ends the edit, such as after a delete, wait for `hide()` instead.
- **Preview unsaved changes as they're made** (4.2.6), beside the controls on desktop. A preview that only shows the last save looks broken. Cover everything that changes the look (copy, layout, which variants are offered), and say on the page what still uses the saved version.
- **Keep drafts out of the live version.** If the preview is an iframe that takes drafts through `postMessage`, listen only on the preview page, and check both `event.origin` and `event.source`. Have the preview announce when it's ready, then send the current draft, or edits made while it loads are missed. What shoppers see should have no code that accepts a draft.

## 3. Prove it the way the reviewer will

Run this on a fresh development store with the production app version, before the first submission and after every fix:

1. Install from the listing or install link, as a stranger would.
2. Follow your testing instructions literally, using only what the instructions provide. If a step needs knowledge that isn't in the instructions, the instructions or the app are wrong.
3. Check every claim the listing and the instructions make, end to end, including combinations (for example, two discounts that are supposed to stack). Don't defer a known bug in a path the listing promises.
4. On each page that edits something, inside Shopify admin:
   - Change a field. The preview follows and the save bar appears.
   - Try to leave through an in-app link, Shopify's menu, and the browser's Back button. The edit survives each one.
   - Discard, and check that the form and the preview both go back.
   - Make a save fail, and check that the edit is still there.
   - Save, and check that the live version shows the change.
   - Repeat at phone width, where the bar looks different (*observed:* ✕ and ✓ instead of Discard and Save).
5. Confirm the released app version contains the fix. `shopify app deploy` releases extensions separately from your own server deploy, so check the active version in the Partner Dashboard.
6. Uninstall, and check that data is cleared and the uninstall webhook fired.

Record what you ran, on which store, and the results. That record becomes the testing instructions and the screencast script. If a later change moves a control they mention, such as Save, update both.

## 4. Clear the submission checklist

- **Read the current requirements list item by item** before ticking the requirements confirmation. A self-review that only checks the code misses install-order and embedding rules. Shopify's optional AI self-review ([pass app review](https://shopify.dev/docs/apps/launch/app-store-review/pass-app-review)) helps, but it isn't a substitute for the run in section 3.
- **Listing:**
  - Even an unlisted app needs the full listing: a 1200×1200 icon, 3–6 desktop screenshots at 1600×900, a feature image without Shopify logos, privacy policy and support URLs, pricing (a free plan counts), and testing instructions with any test credentials (4.5.4).
  - *Observed:* the dashboard rejects listing URLs containing "Shopify", even in the path.
  - *Observed:* the testing instructions field held about 2,800 characters.
- **Screencast** (4.5.3): in English or with English subtitles. Make it a real recording of installing and using the app on a development store, a few minutes long (*observed:* the dashboard asked for 3–8 minutes), at a public URL. *Observed:* Google Drive links were accepted once and rejected later, so use a video host. A narrated slideshow of screenshots isn't a substitute. See [screencast notes](references/field-notes.md#recording-the-screencast).
- **Automated embedded-app checks** (*observed* in the dashboard: "Latest App Bridge script", "Session-token authentication", "Immediately authenticates after install") are driven by telemetry from a real browser session.
  - If they stay pending, open the app from Admin → Apps in a clean browser profile without ad or privacy blocking.
  - Stay inside the app for a few minutes, and confirm in the network log that requests to Shopify's telemetry endpoints succeed.
  - The dashboard can take hours to refresh. Proving that authentication works isn't enough.
- **Checks expire** (*observed*): automated checks went stale after about 30 days, and "Submit for review" or "Submit fixes" stayed disabled until they were re-run.
- **Submitting is an outward action.** Ask the user before clicking "Submit for review" or "Submit fixes". *Observed:* "Submit fixes" submits immediately, with no confirmation form.

## 5. After submitting

- **Watch the inbox, not just the dashboard.**
  - *Observed:* the dashboard only says "Paused". The reason, and sometimes the reviewer's screencast, comes by email to the app's review contact, from a no-reply address.
  - Schedule a daily check of that inbox and of Partner Dashboard → Distribution → App Store until approval.
  - Re-enable the check whenever it's paused.
- **Act on a pause the same day.** Watch the reviewer's screencast first, because it shows exactly where they got stuck. Fix the root cause, re-run section 3, update the testing instructions and screencast, then submit fixes. A fix left waiting a week costs the same week in approval time.
- **Capabilities are read-only while paused** (*observed*). If a wrong capability blocks "Submit fixes" (for example a theme-extension check for an app with no theme extension), ask Partner Support to correct it. That took several days in 2026.
- **After approval, before switching production over:** install the app on one production store, place a test cart (no order) for every pricing or data path, and only then retire the old setup, keeping it available for rollback.

## Report

- The distribution decision and why.
- The section 3 run: store, app version, each step and its result.
- Checklist status: listing, screencast URL, automated checks, requirements confirmation.
- Submission state with its date, and who is watching the inbox.
