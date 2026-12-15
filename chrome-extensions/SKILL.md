---
name: chrome-extensions
description: >
  Build and publish Chrome Extensions using Manifest V3 best practices. Use this skill
  whenever the user asks to create, modify, debug, or understand Chrome browser extensions,
  add-ons, or anything involving the Chrome Extensions API. Trigger on mentions of: 'Chrome
  extension', 'browser extension', 'manifest.json', 'content script', 'service worker' (in
  browser context), 'popup' (in browser extension context), 'side panel', 'chrome.* API',
  'declarativeNetRequest', 'omnibox', 'context menu' (in extension context), 'userScripts',
  'user script', 'script manager', or any request to build functionality that integrates with
  the Chrome browser UI. Also trigger for publishing to the Chrome Web Store: 'publish
  extension', preparing an extension for publishing, responding to a review rejection, writing
  permission justifications, or drafting a privacy policy.
---

<!-- Adapted from GoogleChrome/modern-web-guidance. SuperCorks split the upstream guide by topic. See UPSTREAM.md. -->

# Chrome Extensions

Build production-quality Chrome extensions using Manifest V3 and publish them to the Chrome Web Store.

## Part 1 — Building Extensions

### Mandatory Rules

These address the most common causes of broken extensions. Violating any produces a non-functional build.

Read the relevant rules and examples for each feature. Paths starting with `references/` are relative to the skill root.

**[Icons, side panels and code execution](references/icons-panels-and-sandbox.md)**

1. Icons: only reference files you create — or omit icons entirely
2. Side panel: you MUST provide a way to open it
3. Code execution: sandboxed iframes ONLY

**[Tab URLs, async calls, DOM updates and worker state](references/tabs-and-workers.md)**

4. `tab.url` requires the `tabs` permission
5. Always use async/await — never `.then()` chains
6. Content scripts: don't block the main thread
7. Service workers are ephemeral — never store state in variables

**[Sign-in, menus, Prompt API, toolbar actions, activeTab and DevTools](references/identity-and-ui.md)**

8. chrome.identity: extension ID differs between dev and production
9. Context menus: show user feedback after action
10. Prompt API: available in service workers, popup, and side panel
11. `chrome.action` API requires `action` in manifest
12. `activeTab` only works on direct user gestures — not from side panels
13. DevTools panel URLs are relative to the extension root

**[Offscreen documents, notifications and badges](references/offscreen-and-notifications.md)**

14. Offscreen documents have NO access to most chrome.* APIs
15. Notifications and badge icons must reference real image files

**[Recording state, tab capture and desktop capture](references/capture.md)**

16. Tab capture: guard against double-start with state locking
17. `chrome.desktopCapture` requires a target tab with URL access

**[User scripts, window methods and permission requests](references/scripts-and-permissions.md)**

18. User scripts: four non-obvious pitfalls
19. `chrome.windows` has NO `.query()` method — use `getAll`, `getLastFocused`, or `getCurrent`
20. `chrome.permissions.request()` in the service worker must be called with no `await` before it in the message listener

### Always Manifest V3

Never generate Manifest V2 code.
- `background.service_worker` not `background.scripts`
- `chrome.action` not `chrome.browserAction`
- `chrome.scripting.executeScript` not `chrome.tabs.executeScript`
- `host_permissions` is separate from `permissions`
- No inline scripts in HTML — use `<script src="file.js">`
- No inline event handlers — use `addEventListener`

---

## Part 2 — Publishing to the Chrome Web Store

Manage `CHROMEWEBSTORE.md` — the single source of truth for all Chrome Web Store listing
metadata, permissions justifications, privacy disclosures, version history, and publishing
readiness for a Chrome extension project.

### Core Workflow

Every time you touch a Chrome extension project in a way that affects its store presence,
update (or create) `CHROMEWEBSTORE.md` in the project root. The file tracks everything the
developer needs to fill out in the Chrome Developer Dashboard, so they can copy-paste from
a single doc instead of scrambling at publish time.

#### When to create CHROMEWEBSTORE.md

Create it the moment any of these happen:
- The user says they want to publish an extension
- The user asks to "prepare for the store" or "get ready to publish"
- You're building a new extension that will clearly end up on the store
- The user asks about store listing requirements

Use the template in `references/webstore/chromewebstore-template.md` as your starting point. Read it
before generating the file.

#### When to update CHROMEWEBSTORE.md

Update it whenever:
- **User-facing changes**: Bump the "Last Updated" date, update the feature list in
  descriptions, and add an entry to Version History
- **manifest.json changes**: If permissions, host_permissions, or content_scripts changed,
  update the Permissions Justification section — every permission needs a plain-English
  reason the review team can understand
- **New release**: Add a Version History entry with version number, date, and summary
- **Privacy-relevant changes**: If data collection, storage, or transmission changed,
  update the Privacy & Data Use section and the privacy policy
- **Asset changes**: If icons or UI changed, note which screenshots need refreshing
- **Rejection response**: If the user reports a CWS rejection, update the file with the
  fix and add a note to Version History

Read [store copy, disclosures and pre-publish checks](references/store-preparation.md) when preparing or revising the listing.

---

## Reference Files

For detailed API patterns and publishing guidance, read the relevant file BEFORE writing code or content:

| Topic | Reference |
|-------|-----------|
| Permissions | [references/extensions/permissions.md](references/extensions/permissions.md) |
| Side panels | [references/extensions/side-panel.md](references/extensions/side-panel.md) |
| Content scripts & DOM | [references/extensions/content-scripts.md](references/extensions/content-scripts.md) |
| Popups | [references/extensions/popup-ui.md](references/extensions/popup-ui.md) |
| Service worker lifetime | [references/extensions/service-worker.md](references/extensions/service-worker.md) |
| Code execution & CSP | [references/extensions/csp-sandbox.md](references/extensions/csp-sandbox.md) |
| API calls | [references/extensions/api-calling.md](references/extensions/api-calling.md) |
| Declarative Net Request | [references/extensions/declarative-net-request.md](references/extensions/declarative-net-request.md) |
| Chrome Prompt API | [references/extensions/prompt-api.md](references/extensions/prompt-api.md) |
| DevTools panels | [references/extensions/devtools.md](references/extensions/devtools.md) |
| Authentication | [references/extensions/auth-identity.md](references/extensions/auth-identity.md) |
| Context menus | [references/extensions/context-menus.md](references/extensions/context-menus.md) |
| Omnibox | [references/extensions/omnibox.md](references/extensions/omnibox.md) |
| Storage | [references/extensions/storage.md](references/extensions/storage.md) |
| Tab & window management | [references/extensions/tab-management.md](references/extensions/tab-management.md) |
| Tab/desktop capture | [references/extensions/media-capture.md](references/extensions/media-capture.md) |
| User scripts | [references/extensions/user-scripts.md](references/extensions/user-scripts.md) |
| Message passing | [references/extensions/message-passing.md](references/extensions/message-passing.md) |
| Icons | [references/extensions/icons.md](references/extensions/icons.md) |
| CHROMEWEBSTORE.md template | [references/webstore/chromewebstore-template.md](references/webstore/chromewebstore-template.md) |
| Privacy policy guidance | [references/webstore/privacy-policy.md](references/webstore/privacy-policy.md) |
| Pre-publish review checklist | [references/webstore/review-checklist.md](references/webstore/review-checklist.md) |
| Store listing tips & rejections | [references/webstore/store-listing.md](references/webstore/store-listing.md) |

## Output Checklist

Verify EVERY item before delivering:

- [ ] `manifest_version: 3` — no V2 APIs anywhere
- [ ] All icon files referenced in manifest exist as real files with correct dimensions — or icons are omitted
- [ ] Side panel has an explicit open trigger (not just a manifest declaration)
- [ ] Code execution uses sandbox/blob/srcdoc — no `eval()` in extension pages
- [ ] `tabs` permission declared if `tab.url` or `tab.title` is accessed
- [ ] All code uses `async`/`await` — no `.then()` chains
- [ ] Content scripts batch DOM updates with `requestAnimationFrame`
- [ ] Service worker stores NO state in global variables — uses `chrome.storage`
- [ ] No inline scripts or event handlers in HTML
- [ ] Context menu actions show user confirmation
- [ ] `"action": {}` (or more) present in manifest if using `chrome.action.*` APIs
- [ ] If reading/scripting tabs from a side panel: use `tabs` + `host_permissions` (NOT `activeTab`)
- [ ] DevTools panel paths in `chrome.devtools.panels.create()` are relative to extension root
- [ ] Offscreen documents use ONLY `chrome.runtime` messaging — no `chrome.downloads`, `chrome.action`, etc.
- [ ] All image refs in `chrome.notifications`, `chrome.action.setIcon`, etc. point to real files (or use data URLs)
- [ ] Tab/desktop capture uses state locking to prevent double-start errors
- [ ] `chrome.desktopCapture.chooseDesktopMedia` passes `targetTab` with `tabs` permission
- [ ] `chrome.windows` calls use `getAll`/`getLastFocused`/`getCurrent` — NOT `.query()` (it doesn't exist)
- [ ] `chrome.permissions.request()` in a service worker `onMessage` listener is called with no `await` before it (gesture is lost after the first async gap)
- [ ] `chrome.userScripts` availability checked before use (API throws if user hasn't enabled it)
- [ ] User script configs persisted in `chrome.storage` and restored on `runtime.onInstalled` `"update"` reason
- [ ] `configureWorld({ messaging: true })` called before user scripts send messages; listening on `onUserScriptMessage` not `onMessage`
- [ ] `ScriptSource` entries each have exactly one of `code` or `file` (not both, not neither)
- [ ] User script `id` values do not start with underscore
- [ ] `sidePanel.setPanelBehavior` uses `openPanelOnActionClick` — NOT `openPanelOnActionIconClick`
- [ ] Error handling on all async operations
- [ ] `host_permissions` scoped to specific domains (not `<all_urls>` unless needed)
- [ ] `return true` in `onMessage` listeners with async responses
- [ ] Any use of `"tab"` in `chrome.contextMenus` `contexts` requires Chrome M150+
