---
name: web-computer-use
description: Coordinate local web work in Chrome, Comet, Brave, and Safari on this Mac, including background BrowserSkill (`bsk`) for Codex and Claude, named profile connections, parallel Chrome/Brave plugin sessions, Keeper/passkey authentication through Computer Use, browser reservations, and busy-browser fallback. Use alongside the browser control skills, not for browser-profile migration or API-only tasks.
---

# Web Computer Use

## Choose the browser and control surface

Use this coordination layer before operating a local browser. Prefer an applicable connector, API, or CLI for semantic work unless the user explicitly requests browser interaction.

**Codex and Claude, including T3 Code.** Honor explicit browser, profile and tool choices, including an explicit T3 preview. Otherwise prefer the background Agent Window in `$browser-skill` (`bsk`). Read the installed skill and [BrowserSkill setup and profile selection](references/browser-skill.md) first. Reserve shared plugin access before connection checks.

If BrowserSkill cannot do the work, use a background alternative compatible with the required browser, profile, and account. For the Chrome plugin, read the installed `chrome:control-chrome` skill and [plugin connections and named profiles](references/plugin-connections.md). Never switch tools to bypass a denial.

**Ask before taking focus** unless the user explicitly authorized it. This includes `--focus`, activating or launching a window, opening a disconnected profile, and switching to native Computer Use. A browser or profile choice alone grants no such permission. Release reservations before asking. For authorized desktop work, read the installed `computer-use:computer-use` skill when available and [desktop transitions and authentication](references/desktop.md).

Choose the Chrome profile in this order:

1. The user's explicit choice for this task.
2. Applicable project `AGENTS.md` instructions.
3. Clear task context, such as a supplied tab or a known, verified project/account-to-profile association.
4. The profile whose **visible display name is Default**.

Do not equate that display name with the on-disk `Default` directory. Chrome may combine account and profile labels, such as `Simon (Default)`; match the visible profile label rather than requiring the entire menu item to equal `Default`. Use supported connection metadata or the profile menu through Computer Use to verify the profile. The plugin's family selector alone does not establish which profile it controls. Do not invent profile-selection APIs, infer an account solely from a project's name, or inspect browser profile databases, cookies, local storage, passwords, or session files. The one exception is `scripts/bsk_profiles.py`, which reads only the BrowserSkill extension's own `bsk_instance_id` setting and `Local State` display names; do not read those stores any other way.

If the profile is ambiguous or Default is missing, check the profile helper or connection metadata first. Inspect the UI only with focus permission and an exclusive reservation. If no clear match remains, release the reservation and ask which profile to use; do not create, rename, or silently substitute a profile. `--profile` in the helper records a label only; it does not select or verify a profile.

For authorized desktop [Chrome profile switching](references/chrome-profiles.md), use the native macOS
Window menu to select an existing profile window. Verify the profile, controls and
screenshot from fresh state. A window name alone never proves identity.

Honor explicit browser/profile choices and firm project instructions. Pass `--pinned` and omit fallbacks in those cases. When the choice is open, try suitable background connections in Chrome then Brave. Only with focus permission consider desktop fallbacks in order Chrome → Comet → Brave → Safari. Skip unsuitable browsers and accounts. Never migrate authentication state to make a fallback work. A browser being free is not evidence of the correct account.

## Reserve before operating

Use [scripts/browser_lock.py](scripts/browser_lock.py) for all reservations, including before browser connection checks and desktop profile inspection. Read [references/locking.md](references/locking.md) when first using the helper or handling contention, transitions, or recovery. Never implement locks by checking whether a file exists.

| Operation | Reservation |
| --- | --- |
| BrowserSkill or plugin page work in Chrome or Brave | Shared access to that browser |
| Computer Use in any browser, including Chrome profile selection and Keeper | Exclusive access to that entire browser **and** the desktop |

Reservations cover every profile of a browser. Different profiles do **not** isolate Computer Use: agents still share the desktop's mouse, keyboard, and focus, including across different browsers. Plugin work in one browser may coexist with Computer Use in another; plugin work and Computer Use in the same browser may not. Each agent uses its own owner identifier and token, even when agents share a task or repository. Include `--task-name` with the actual current task title when available. The helper uses `CODEX_THREAD_ID` automatically, or accepts an explicit `--thread-id`; never infer an ID from the owner label. Obtain a missing title from the available task metadata tools when practical, otherwise leave it absent. Record the selected browser, intended/verified profile, control surface, token, and owner in task context; do not put credentials or page contents in lock metadata.

Only a successful `acquired` or `renewed` response grants access, and only for its returned browser and mode. Renew before every browser-action batch. Keep batches bounded to at most 60 seconds and shorter than the lease's remaining life. Do not leave asynchronous browser actions running outside that batch. If an operation is still running near expiry, renew the lease while observing it; never silently allow access to expire underneath an in-flight action. A lost or expired reservation requires reacquisition and a fresh view of the page before further actions.

Keep one original contention deadline across candidate browsers and helper retries: **at most 600 seconds total per acquisition episode**. Use short, yielding tool waits so the user receives a meaningful update at least once a minute; the helper also emits waiting events every 30 seconds. On timeout, report the blocked browser/desktop resources and return useful completed work. Do not start another ten-minute wait without new user direction or a changed task phase.

## Profiles, authentication, and transitions

- Use only the active tool's documented tab APIs, each session's own tabs, or explicitly claimed user tabs. Never operate another agent's tab or assume an old handle survived a handoff. Keep a distinct reservation for each browser used; a Chrome lease does not reserve Brave.
- In BrowserSkill, hand sign-in, CAPTCHA, passkey approval, consent, payment and other human steps to the user in the current session as described below. Never handle secret values or change authentication methods to get around a block.
- For authorized desktop steps such as native dialogs, profile UI or Keeper, acquire exclusive browser and desktop access first. Do nothing while waiting. A timed-out upgrade loses the old lease.
- Verify the account from non-secret labels and recheck the profile before returning
  to plugin work. Respect tool denials and never silently switch accounts.

## Release, hand off, and finish

Release immediately on completion, failure, cancellation, or **any pause for user input**. Never renew while waiting for the user. If an action unexpectedly requires approval, release as soon as control returns. Preserve the page during handoff.

**BrowserSkill handoff in Codex and Claude.** Release the reservation without closing the tab or stopping the session. Run `bsk request-help --session <id> --prompt "..."` for that task, adding `--completion-criteria` for a reliable success signal. On `continued` or `completed`, reacquire the reservation and run `bsk sync --session <id>` before continuing. On timeout or cancellation, leave the page open and tell the user. If help is disabled, respect that setting and ask the user to complete the step in the existing window.

**Other tools.** Use the active tool's supported handoff and tab preservation features. Temporary tabs may close at turn end. Never transfer secret authentication URLs through chat or shell commands, or switch to desktop control without permission.

After the user replies, reacquire access, verify the browser/profile and page again, and refresh UI elements or tab handles as appropriate. Do not replay stale clicks or assume authentication succeeded.

At the end, if the user explicitly specified a Chrome profile and it is not already documented for the project, ask whether to record that preference in the project's `AGENTS.md`. Release reservations before asking. Do not edit the file without agreement; if there is no project, do not invent one or suggest a global change instead.

These locks are cooperative; they cannot stop the user or agents that do not follow this skill. They never alter the browsers' native lock files. Follow current tool permissions, confirmation requirements, and the user's applicable instructions; a reservation grants coordination access, not authorization for a purchase, deletion, message, or other external action.

The user's browser-action preferences are to treat non-destructive setup (OAuth clients, API keys, webhooks, applications, and similar integrations) as pre-approved, and to ask immediately before destructive actions or actions that incur or commit money, including purchases, paid subscriptions, billing changes, and usage commitments. Preserve any stricter action-time confirmation required by the current tool or higher-priority policy.

## Optional status extension

The [status extension](references/extension.md) only observes reservations. Never install
it automatically or rely on it to reserve access or verify a profile.
