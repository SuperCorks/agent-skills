## Errors

Scripts print JSON errors to stderr with a stable `code` and a remediation:

| Code | Meaning |
| --- | --- |
| `PASTEL_AUTH_MISSING` | No `PASTEL_ACCOUNTS`, managed zshrc token, or `PASTEL_API_TOKEN` |
| `PASTEL_AUTH_INVALID` | The token is invalid, expired, or lacks access |
| `PASTEL_ACCOUNT_AMBIGUOUS` / `PASTEL_ACCOUNT_NOT_FOUND` / `PASTEL_ACCOUNT_INVALID` | Pick or fix the `--account` alias |
| `PASTEL_URL_INVALID` | Not a Pastel URL, or not a share link where one is needed |
| `PASTEL_NOT_FOUND` / `PASTEL_CANVAS_NOT_FOUND` / `PASTEL_COMMENT_NOT_FOUND` | Nothing matched the id, slug, name, or comment number |
| `PASTEL_CANVAS_AMBIGUOUS` | `--canvas-name` matched several canvases |
| `PASTEL_STATUS_INVALID` | Not one of `active`, `in-progress`, `in-review`, `resolved` |
| `PASTEL_VERSION_EXISTS` / `PASTEL_VERSION_TOO_SOON` | The version guard stopped a likely duplicate |
| `PASTEL_INPUT_INVALID` | An input JSON file is missing or has the wrong shape |
| `PASTEL_PLAYWRIGHT_MISSING` | No Playwright or browser for `capture.mjs` |
| `PASTEL_RATE_LIMITED` | Wait and retry |
| `PASTEL_API_ERROR` | Any other API response; read `details` |
