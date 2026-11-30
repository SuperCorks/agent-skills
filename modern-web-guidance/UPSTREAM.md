# Upstream source

This skill is vendored from `GoogleChrome/modern-web-guidance`, folder `skills/modern-web-guidance/`,
at commit `2b4aa13a72dd47cd135b06ce5abfccd92e19b24f` (2026-11-23, package version 1.0.2):
<https://github.com/GoogleChrome/modern-web-guidance/tree/2b4aa13a72dd47cd135b06ce5abfccd92e19b24f/skills/modern-web-guidance>

`guides/` is the bundled guide corpus. The skill itself fetches guides through the
`modern-web-guidance` npm CLI (`npx -y modern-web-guidance@latest search|retrieve`), so agents get
current guidance even between refreshes of this copy; `guides/` is the offline reference. The CLI
sends anonymous telemetry (agent name, guide IDs, search queries) to Google unless
`DISABLE_TELEMETRY=1` is set; see the upstream README.

Added locally: this file and `LICENSE` (the upstream repository's Apache-2.0 license). `SKILL.md`
has these local edits; no other files differ from upstream:

1. The `search`, `retrieve`, and `legacy-scan` commands are prefixed with `DISABLE_TELEMETRY=1`,
   so the CLI sends no telemetry to Google.
2. The "Telemetry off" bullet under "Using npx / pnpx", between the
   `<!-- local-addition:start -->` and `<!-- local-addition:end -->` markers.

The variable goes on each command, not in a shell profile, because Claude Code also reads
`DISABLE_TELEMETRY` and a global export would switch off its telemetry too.

To refresh:

1. Clone `GoogleChrome/modern-web-guidance` into a scratch directory and note the new commit.
2. Replace this folder's contents with upstream `skills/modern-web-guidance/`, keeping `UPSTREAM.md`, and copy
   the root `LICENSE` again.
3. Redo local edit 1 on every CLI command in the new `SKILL.md` and paste back the
   local-addition section unchanged. Check the upstream README that `DISABLE_TELEMETRY` is still
   the opt-out.
4. Update the commit, date, and version above.

## License

Apache-2.0 (© Google LLC and contributors), per the upstream `LICENSE` and `package.json`.
