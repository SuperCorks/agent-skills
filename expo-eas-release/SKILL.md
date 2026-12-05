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
2. Find the binaries in the field: the latest store or TestFlight build per platform and profile (`eas build:list --platform <ios|android> --build-profile <profile>`), with its build ID and runtime version.
3. Compare the native fingerprint of the change with each of those builds, using the profile's real environment (its `env` block and its EAS environment):

   ```bash
   eas fingerprint:compare --build-id <shipped-build-id> --environment <environment>
   eas fingerprint:generate --build-profile <profile> --platform ios --json   # when you need the sources
   ```

4. Resolve the change's runtime version the way the update will be published. `expo-updates` reads local `.env*` files but not `eas.json`'s `env` blocks or EAS environments, so run it inside the EAS environment and export any profile `env` values the app config reads (`eas update` does not read a build profile's `env` block either):

   ```bash
   eas env:exec <environment> 'npx expo-updates runtimeversion:resolve --platform ios'
   ```

5. Decide per profile and platform:
   - **Fingerprint unchanged and runtime equal to the shipped build's:** an EAS Update published to the branch that build's channel points to reaches it.
   - **Fingerprint changed:** the native side changed. Existing binaries cannot run the new code safely, even when the runtime string is unchanged (the `appVersion` and manual policies do not change it on their own). Bump the runtime and ship new binaries for that profile.
   - **Runtime changed but fingerprint unchanged** (for example a version string written into a hashed file): prefer moving that value out of the runtime inputs over shipping binaries, and say which you chose.
6. Report a table: profile, platform, shipped build and its runtime, fingerprint changed yes or no, change runtime, channel → branch, and "OTA reaches existing builds" yes or no. Never write "no new binary needed" without it.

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
