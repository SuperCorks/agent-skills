# Upstream source

This skill is adapted from `GoogleChrome/modern-web-guidance`, folder `skills/chrome-extensions/`,
at commit `2b4aa13a72dd47cd135b06ce5abfccd92e19b24f` (2026-11-23, package version 1.0.2):
<https://github.com/GoogleChrome/modern-web-guidance/tree/2b4aa13a72dd47cd135b06ce5abfccd92e19b24f/skills/chrome-extensions>

SuperCorks moved the examples for the 20 mandatory rules and the store preparation steps
from the upstream entry into seven topic guides directly under `references/`.
The entry indexes the rules and links to the API and store guides. The original
`references/extensions/` and `references/webstore/` files are unchanged.
This file and a copy of the upstream Apache-2.0 `LICENSE` were added locally.

To refresh:

1. Clone `GoogleChrome/modern-web-guidance` into a scratch directory and note the new commit.
2. Diff upstream `skills/chrome-extensions/` against the pinned commit above. Apply changes
   to the matching numbered rules, store guide and entry file. Keep the local index and notices.
3. Refresh both upstream reference directories and the root `LICENSE`. Update the pin,
   date and version above, then run `npm run validate -- chrome-extensions` in the catalog.

## License

Apache-2.0 (© Google LLC and contributors), per the upstream `LICENSE` and `package.json`.
