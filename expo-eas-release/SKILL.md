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

## 1. Compare the change with the builds people actually have

1. Read the project's `runtimeVersion` setting in `app.json` or `app.config.*` (for example `policy: "appVersion"` or `policy: "fingerprint"`), the build profiles in `eas.json`, and which update branch each channel points to (`eas channel:list`).
2. Find the builds users actually run: the build number live in App Store Connect and Google Play (not one awaiting review), then its EAS build ID (`eas build:list --platform <ios|android> --build-profile <profile>`). Check that it has updates enabled and points at this project (`updates.enabled`, `updates.url`).
3. Fingerprint the change with the profile's configuration and compare it with the shipped build's fingerprint:

   ```bash
   EXPO_NO_DOTENV=1 eas fingerprint:generate --build-profile <profile> --platform ios --json
   eas build:list --platform ios --build-profile <profile> --status finished --json   # the shipped build's fingerprint.hash
   eas fingerprint:compare <shipped-hash> <generated-hash>
   ```

   Pass two hashes; `fingerprint:compare` ignores `--build-id` when a hash is given. `EXPO_NO_DOTENV=1` keeps local `.env` files out, as EAS builds do. If the comparison lists only environment-derived inputs (`extra`, `eas.json`), check that you generated with the same variables the build used before concluding anything changed.
4. Resolve the runtime the publish will use, with only the variables `eas update` or the CI publish job will receive. `eas update --environment` sets `EXPO_NO_DOTENV=1` and does not read a build profile's `env` block; `expo-updates` reads only the process environment:

   ```bash
   eas env:exec <environment> 'EXPO_NO_DOTENV=1 npx expo-updates runtimeversion:resolve --platform ios'
   ```

   If a runtime-affecting variable exists only in a build profile's `env` block, move it to the EAS environment or pass it to the publish command as well.
5. Decide per profile and platform from the sources the comparison lists:
   - **No change, and the runtime equals the shipped build's:** an EAS Update published to the branch that build's channel points to reaches it.
   - **Native sources changed** (native modules, config plugins, native configuration): existing binaries cannot run the new code safely, even if the runtime string is unchanged under the `appVersion` or a manual policy. Bump the runtime and ship new binaries.
   - **Only non-native inputs changed** (for example a version string, `extra`, or a `submit` setting in `eas.json` or app config, all hashed by default): no native change, but under the `fingerprint` policy the runtime moved, so existing builds will not receive the update. Move the value out of the hashed inputs (`.fingerprintignore`, or `sourceSkips` in `fingerprint.config.js`) or ship binaries, and say which.
6. Report a table: profile, platform, shipped build and its runtime, sources changed (native or not), change runtime, channel → branch, updates enabled, and "OTA reaches existing builds" yes or no. Never write "no new binary needed" without it.

## 2. Build release configuration for native changes

Development clients hide failures. For native configuration, plugins, deep links, widgets, Live Activities, and notifications:

- build a release-configuration binary (a `preview` or `production` profile, or a local release build) before merging, and check it launches;
- open every link a widget, notification, or Live Activity opens, and confirm each lands on a real screen.

## 3. Check what a new package adds to the binary

Config plugins can add permissions, entitlements, and background modes by default. After adding or upgrading a package that ships a plugin:

- compare `Info.plist`, entitlements, and the Android manifest with the base (`npx expo config --type introspect` shows them without a prebuild);
- on Android, read the permissions of the step 2 release build (the merged manifest, or `aapt2 dump permissions` on the APK), because libraries declare permissions in their own manifests that merge only at build time;
- remove any permission or background mode the app does not use, through the plugin's options or `android.blockedPermissions`. App review rejects unused background modes and permissions.

## Report

- The runtime table from step 1.
- Release builds made, what was launched and tapped, and on which platforms.
- Permissions, entitlements, or background modes added or removed.
- The resulting plan: OTA update only, new binaries for named profiles, or both, in order.
