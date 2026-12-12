---
name: remote-heylogin
description: Start or reuse Simon's dedicated remote Chrome on sim.agents.hoptech.ca for supervised heylogin sign-in with Android approval. Use for remote browser pairing, passkeys, password or TOTP autofill, testing a fresh approval, relocking and website sign-out. For ordinary local Chrome or Keeper tasks use web-computer-use.
---

# Remote heylogin

Keep **browser pairing**, **heylogin unlock** and **website sign-in** separate. Reuse the pairing. Start each fresh-approval task signed out of the site with this browser locked in heylogin. End with the site signed out and the browser locked again. A phone swipe can unlock multiple credentials. It does not guarantee one approval per site or per action.

## Before opening

- Establish the requested site, account and task. Use the verified origin and non-secret account labels. Never read, request, type, copy, log or export passwords, OTPs, passkey material, QR data, recovery codes or session tokens. No vault browsing, profile copying, cookie inspection, debugging port or pasted authentication URL. Avoid capturing the QR or any revealed secrets in screenshots.
- Read [remote-hosts](../remote-hosts/SKILL.md) for host trust and [web-computer-use](../web-computer-use/SKILL.md) for browser selection, reservations and handoff. Use native Computer Use for the viewer. Keep ordinary local Keeper sessions separate. Never substitute a local signed-in session for a remote test.
- The owner handles heylogin pairing, unlock and credential selection. [heylogin terms §5](https://www.heylogin.com/en/terms-of-use) exclude automated and indirect access under the direct single-user license. Partner terms can differ. Unless applicable rights permit automation, hand the owner the sign-in before interacting with heylogin. Continue the authorized website task after sign-in. A login does not authorize messages, purchases, new credentials or other account changes.
- Only use trusted computers. Processes with access to the viewer machine or Docker account may access the display or profile. Prefer a dedicated vault containing only approved logins. The persistent Chrome profile can retain cookies and site data. Never transmit the profile or expose a viewer, VNC or debugging port publicly.

## Start the browser

From the Mac, use Python 3.9+ and the configured SSH host. The helper verifies the pinned host key and rootless Docker. Keep the launcher running in a yielding command session. Save its full session ID and viewer address for this task only.

```sh
helper="$HOME/.agents/skills/remote-heylogin/scripts/browser.py"
python3 -B "$helper" status
# Build if missing or refreshing Chrome while idle
python3 -B "$helper" build
# Normal use with the existing profile
python3 -B "$helper" open --minutes 30
```

- If busy, leave the other session alone. If the profile is absent, use the setup flow only with authorization for persistent pairing. An existing volume alone cannot prove that the extension is paired.
- For an isolated display check use `open --temporary --minutes 5`. This starts an empty memory-backed profile. Never pair this mode for ongoing use.
- For an agent already inside sim, put `--on-host` before the subcommand. Its viewer is on the remote loopback. For an authorized Mac companion, tunnel the printed port using `ssh -NT -o ExitOnForwardFailure=yes -L 127.0.0.1:PORT:127.0.0.1:PORT sim.agents.hoptech.ca` with both PORTs replaced by that number. Close only that tunnel on completion. Prefer starting from the Mac when possible. If no approved UI is available, leave the browser locked and arrange the owner handoff.
- Reserve the selected **outer** browser and desktop before use. Open the printed loopback URL in a dedicated normal window. Verify the address and **Remote Chrome | sim | heylogin** banner, then the **inner** Linux Chrome address bar. Use native clicks and printable keystrokes in that inner window. Clipboard sharing is disabled. Renew before each action batch.
- For each user step leave the viewer open, use the supported takeover flow and release the desktop reservation while waiting. Identify the site, account and Linux Chrome request in one line. After the reply reacquire access and recheck both windows, origin and account. Never replay an approval click.

## Pair once

1. With first-time authorization and no profile, run `python3 -B "$helper" open --enroll`. It creates the labeled Docker volume `remote-heylogin-profile` and opens the [Chrome Web Store beta](https://chromewebstore.google.com/detail/heylogin-%E2%80%93-password-manag/pggafokhnhmepobjlhgaibeblogakipe). Verify the publisher heylogin.com and extension ID `pggafokhnhmepobjlhgaibeblogakipe`. Keep Chrome sync off. No guest/incognito window.
2. Have the owner install the extension and use **Connect another laptop/PC** in heylogin on Android to scan the live pairing QR directly. Do not relay the image in chat. If needed and authorized, have the owner check **Passkeys** in [beta settings](https://heylogin.app/settings/beta).
3. Set the [login duration](https://help.heylogin.com/en/features/settings/set-login-duration) in **remote Chrome** at heylogin.app. If unlocked, choose **Log out** at bottom left. On the login screen use the dropdown on the right, choose **5 minutes** if available or the shortest offered duration, then confirm by signing in on Android. This is an inactivity timer. Activity can extend it.
4. Have the owner lock Linux Chrome on Android. Stop and reopen normally to verify a phone unlock is offered without another QR scan. If setup was interrupted, use normal `open` to resume. If a paired browser unexpectedly asks for a QR, verify the host, profile and extension first. Do not delete the volume, disconnect the device or enroll another one automatically.

## Sign in and verify

1. For a fresh approval, have the owner confirm Linux Chrome is locked on Android. Avoid opening the toolbar popup to check status. It can trigger a request early. If the site is already signed in, pause account work. Sign out of that dedicated session within scope and verify the signed-out screen before retrying. Avoid global sign-out across devices or accounts.
2. For Google, use the requested account on accounts.google.com. Choose **Try another way → Use your passkey** when needed. Verify the heylogin prompt identifies google.com. A password-field suggestion alone does not prove a passkey was used. If a different provider or a new passkey registration appears, stop and check the flow.
3. For passwords or authenticator codes, use only the matching site's normal heylogin autofill with the owner. Hand off manual entry or additional challenges. Never extract the values. Do not silently switch methods.
4. When **Confirm with your phone** appears, wait for the owner to verify and approve that request on Android. A rejection, wrong device, timeout or missing notification is a stop signal. Do not send repeated pushes. If access succeeds without the expected swipe, report reused access and stop before working with private data.
5. Verify the site and account from a non-secret signed-in indicator. For a login test stop there, without reading mail or other private content. For a scoped task perform only the requested work.

## Finish, including after errors

- Sign out of the target session created for this task and verify the signed-out screen. Have the owner lock Linux Chrome on Android without disconnecting it. Preserve the pairing. Leave a pending user handoff open until resolved or timed out.
- Close the task's viewer. Use the full ID **from this task's launch** with `python3 -B "$helper" stop FULL_ID`, then run `python3 -B "$helper" status`. If already expired, verify it stopped. Never stop an unrelated container or remove a volume.
- Closing the viewer alone leaves Chrome running. A watchdog ends the container after the selected lifetime (default 30 minutes, maximum 90). Neither shutdown nor a vault lock signs out websites. If interrupted, flag any unverified sign-out or lock and resolve it on the next authorized opening before accessing data.
- Report the actual sign-in method, whether the owner confirmed a fresh request, site sign-out, vault lock and browser shutdown separately. Do not infer success from a button click or from the existence of storage.
