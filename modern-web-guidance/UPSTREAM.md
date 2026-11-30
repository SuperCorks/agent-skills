# Upstream source

This skill is vendored unmodified from `GoogleChrome/modern-web-guidance`, folder `skills/modern-web-guidance/`,
at commit `2b4aa13a72dd47cd135b06ce5abfccd92e19b24f` (2026-11-23, package version 1.0.2):
<https://github.com/GoogleChrome/modern-web-guidance/tree/2b4aa13a72dd47cd135b06ce5abfccd92e19b24f/skills/modern-web-guidance>

`guides/` is the bundled guide corpus. The skill itself fetches guides through the
`modern-web-guidance` npm CLI (`npx -y modern-web-guidance@latest search|retrieve`), so agents get
current guidance even between refreshes of this copy; `guides/` is the offline reference. The CLI
sends anonymous telemetry (agent name, guide IDs, search queries) to Google unless
`DISABLE_TELEMETRY=1` is set; see the upstream README.

Added locally: this file and `LICENSE` (the upstream repository's Apache-2.0 license). No other
files differ from upstream.

To refresh:

1. Clone `GoogleChrome/modern-web-guidance` into a scratch directory and note the new commit.
2. Replace this folder's contents with upstream `skills/modern-web-guidance/`, keeping `UPSTREAM.md`, and copy
   the root `LICENSE` again.
3. Update the commit, date, and version above.

## License

Apache-2.0 (© Google LLC and contributors), per the upstream `LICENSE` and `package.json`.
