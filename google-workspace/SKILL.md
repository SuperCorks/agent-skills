---
name: google-workspace
description: 'Operate Google Workspace (Drive, Gmail, Calendar, Sheets, Docs, Slides, Chat, Admin, Forms, Tasks…) via the @googleworkspace/cli (`gws`) Rust CLI distributed on npm. Use for any read/write task across Workspace APIs — list/search/upload Drive files (incl. shared drives), send/read mail, manage calendar events, sheets cell ops, etc.'
---

# Google Workspace CLI (gws)

Drive a single CLI — `@googleworkspace/cli`, command name `gws` — to call any Google Workspace API. Built dynamically from Google's Discovery Service, so every API method is exposed as `gws <service> <resource> [sub-resource] <method> [flags]`. Output is JSON by default (also yaml/csv/table). Run via `npx --yes @googleworkspace/cli ...` — no install required.

This is **not** an officially supported Google product; it's a community CLI. Repo: https://github.com/googleworkspace/cli

## When to use

Pick this skill when a task touches Google Workspace user data: Drive files / shared drives, Gmail messages, Calendar events, Sheets cells, Docs content, Slides, Chat, Forms, Tasks, Admin SDK, etc. Pick another tool only when:

- The user has a service-account-based Workspace MCP server already wired up — use it instead.
- The task is GCP/cloud-platform only (BigQuery, GCS, Pub/Sub, etc.) — use `gcloud` / `bq` / `gsutil` directly.
- Read-only public Drive content the user can share via a link — `WebFetch` may be enough.

## Accounts and setup

For multiple accounts or repeatable selection, use the bundled `scripts/gws-account.mjs` helper.
Check the alias with `whoami --account <alias>` and run commands with
`run --account <alias> -- <service> ...`. Keep tokens and exported credential JSON private.

Read [Setup](references/setup.md) for first use, account enrollment, missing scopes,
credential precedence or direct authentication. For writes, follow the permissioning checklist below.

## Command shape

```
gws <service> <resource> [sub-resource] <method> [--params JSON] [--json BODY] [--upload PATH] [flags]
```

- `--params <JSON>` — query-string params for the request (`q`, `pageSize`, `fields`, `corpora`, `supportsAllDrives`, etc.). **Most flexibility lives here**, not in named flags.
- `--json <JSON>` — request body for create/update.
- `--upload <PATH>` — multipart media upload. **Path must be inside the current working directory** (gws sandboxes paths). `cd` to the file's directory first.
- `--upload-content-type <MIME>` — explicit MIME if not inferable.
- `--format <json|table|yaml|csv>` — output format.
- `--page-all` — auto-paginate, emits NDJSON (one page per line).
- `--dry-run` — validate locally, don't call API.

Discover any method's schema:

```bash
npx --yes @googleworkspace/cli schema drive.files.list --resolve-refs
npx --yes @googleworkspace/cli drive files list --help
```

## Service recipes

- [Drive](references/drive.md) for shared drives, searches, folders, uploads, downloads and moves.

- [Gmail](references/gmail.md) for message lists, reads and sending.

- [Calendar](references/calendar.md) for listing and creating events.

- [Sheets](references/sheets.md) for range reads and appends.

## Gotchas

- **Quoting `q`**: when the value contains single quotes (Drive's literal-string syntax), build the JSON via a heredoc / file rather than fighting shell escaping:

  ```bash
  cat > /tmp/p.json <<'JSON'
  {"q":"name contains 'foo'","corpora":"allDrives","includeItemsFromAllDrives":true,"supportsAllDrives":true,"fields":"files(id,name)"}
  JSON
  gws drive files list --params "$(cat /tmp/p.json)"
  ```

- **`--upload` and `--output` path sandbox**: paths outside cwd are rejected with `outside the current directory`. Fix: `cd` to the parent dir, pass a relative or basename path.
- **Editing Google Docs**: the Docs API's `documents.batchUpdate` makes targeted edits, can write them as tracked suggestions (`writeControl.writeMode: "SUGGEST"`), merges with collaborators' changes since a read (`writeControl.targetRevisionId`), accepts or rejects suggestions, and anchors comments (`insertComment`). Read with `includeTabsContent`, `commentsViewMode=COMMENTS_VIEW_MODE_INCLUDED`, and `suggestionsViewMode=SUGGESTIONS_INLINE` to see comments, their positions, and suggestions. Inserted images must come from a public URL. For anything beyond a one-off request, use `html-report-builder`'s `scripts/gdoc.mjs`, which turns semantic operations (replace text, insert components, answer, accept, comment) into these requests with the index arithmetic done for you.
- **Argument naming**: prefer `--params '{…}'` for query/path params; named flags like `--pageSize`, `--q`, `--corpora` are not exposed.
- **Shared drives**: always set `supportsAllDrives:true` (and `includeItemsFromAllDrives:true` on list-style methods). Without these you'll silently see only My Drive items.
- **Token expiry**: `GOOGLE_WORKSPACE_CLI_TOKEN` is a 1-hour access token. Prefer per-account credential files through `scripts/gws-account.mjs`; use ADC tokens only for one-off fallback work.
- **Default OAuth client cannot access Workspace data**: the gcloud built-in client is restricted to `cloud-platform`. Always pass `--client-id-file=` to `application-default login` for Drive/Gmail/etc. scopes, or use `gws auth login` with your own client.
- **Multi-account ambiguity**: if `GOOGLE_WORKSPACE_ACCOUNTS` has multiple aliases, pass `--account <alias>` or set `GOOGLE_WORKSPACE_ACCOUNT` before running the helper.
- **Output is JSON**: pipe through `jq` for transformation. `--page-all` emits NDJSON (one page object per line) — use `jq -s '[.[].files[]]'` to flatten.

## Discovering capabilities

```bash
npx --yes @googleworkspace/cli --help                # top-level services
npx --yes @googleworkspace/cli drive --help          # Drive resources
npx --yes @googleworkspace/cli drive files --help    # files methods
npx --yes @googleworkspace/cli drive files list --help
npx --yes @googleworkspace/cli schema drive.files.list --resolve-refs
```

The CLI also bundles "skills" / workflows (cross-service shortcuts) under `gws workflow ...` (alias `wf`).

## Permissioning checklist

Before running any write op (upload, send, modify, delete), confirm with the user:

1. Which **account alias** is selected (`scripts/gws-account.mjs resolve --account <alias>`) and which Google user it maps to (`scripts/gws-account.mjs whoami --account <alias>`).
2. Which **destination** (drive ID + folder path, or recipient email).
3. The **action** — uploads, sends, deletes are not reversible without effort.
