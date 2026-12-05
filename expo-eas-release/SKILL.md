---
name: expo-eas-release
description: Check whether a change to an Expo app can ship as an over-the-air (EAS Update) update or needs a new store binary, before saying so. Covers runtime version and fingerprint comparison per build profile, release-configuration builds for native changes, and permissions or background modes a new package adds. Use when an Expo or EAS project changes app config, eas.json, config plugins, native dependencies, or packages, or before claiming "OTA is enough" or "no new build needed"; not for ordinary JavaScript-only feature work.
---

# Expo EAS Release

Whether a change reaches existing installs over the air depends on the runtime version, and the runtime version can depend on files that look harmless: `app.config.*`, `eas.json`, config plugins, and native dependencies. Never decide it by reasoning about the diff. Compute it.

## When to run it

- The diff touches `app.json` or `app.config.*`, `eas.json`, a config plugin, a native dependency, `ios/` or `android/`, or adds or upgrades a package that ships native code or a config plugin.
- Anyone is about to say "this can go out as an OTA update", "no new binary needed", or "existing builds will get this".
- Before publishing an EAS Update to a channel that existing store builds listen to.

## 1. Compare the runtime version for every build profile

1. Read the project's `runtimeVersion` setting in `app.json` or `app.config.*` (for example `policy: "appVersion"` or `policy: "fingerprint"`) and the build profiles in `eas.json`.
2. For each profile and platform the change ships to, resolve the runtime version on the base and on the change, with the environment that profile sets: its `env` block in `eas.json` and `EAS_BUILD_PROFILE`.

   ```bash
   EAS_BUILD_PROFILE=production npx expo-updates runtimeversion:resolve --platform ios
   EAS_BUILD_PROFILE=production npx expo-updates runtimeversion:resolve --platform android
   ```

   With the fingerprint policy, also save `npx expo-updates fingerprint:generate --platform <platform>` on both sides and diff them to see which source changed the hash.
3. **Same runtime version on base and change:** an EAS Update reaches existing builds of that profile. **Different:** existing builds will not receive the update; they need a new binary from that profile.
4. Report a table: profile, platform, base runtime, new runtime, and "OTA reaches existing builds" yes or no. Never write "no new binary needed" without it.

When the runtime changes only because of a file that should not affect native code (for example a version string written into `eas.json`), prefer moving that value out of the hashed inputs over shipping new binaries, and say which choice you made.

## 2. Build release configuration for native changes

Development clients hide failures. For native configuration, plugins, deep links, widgets, Live Activities, and notifications:

- build a release-configuration binary (a `preview` or `production` profile, or a local release build) before merging, and check it launches;
- open every link a widget, notification, or Live Activity opens, and confirm each lands on a real screen.

## 3. Check what a new package adds to the binary

Config plugins can add permissions, entitlements, and background modes by default. After adding or upgrading a package that ships a plugin:

- run `npx expo prebuild --no-install` into a scratch copy (or a clean checkout) and diff `Info.plist`, entitlements, and `AndroidManifest.xml` against the base;
- remove any permission or background mode the app does not use, through the plugin's options. App review rejects unused background modes and permissions.

## Report

- The runtime table from step 1.
- Release builds made, what was launched and tapped, and on which platforms.
- Permissions, entitlements, or background modes added or removed.
- The resulting plan: OTA update only, new binaries for named profiles, or both, in order.
