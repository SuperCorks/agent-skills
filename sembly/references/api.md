# Sembly access paths

Verified against a live Pro workspace and Sembly's help center on 2026-12-09. Recheck before changing fields or assuming new capabilities.

## Hosted MCP server (token path)

- Endpoint: `POST https://mcp.sembly.ai/mcp` (EU: `https://mcp-eu.sembly.ai/mcp`, from the docs only). Streamable HTTP MCP, protocol `2025-06-18`; the server reported `Sembly MCP` 2.13.3 (FastMCP).
- Headers: `Authorization: Bearer <smcp_ token>`, `Accept: application/json, text/event-stream`. Responses are SSE `event: message` blocks. Tool calls also worked without `initialize`, but the CLI initializes first as the protocol requires and carries `Mcp-Session-Id` when the server sends one.
- The server sends response headers within ~0.3 s and the message after 4–15 s, sometimes 45 s. The CLI reads the event stream and stops at the matching JSON-RPC response.
- Read-only tools, from `tools/list`:
  - `list_meetings(from_date?, to_date?, title?, limit = 10, max 200)`: processed meetings, newest first. `title` is a case-insensitive substring. Dates are `YYYY-MM-DD`, "started on or after/before". No offset or cursor. Each item has `id` (integer), `title`, `started_at`/`finished_at` (`YYYY-MM-DD HH:MM (UTC)`), `duration_seconds`, `platform`, `owner_name`, `participants` (names).
  - `get_meeting(meeting_id)`: `metadata`, `minutes[]` (`type`, HTML `text`; usually `GENERIC` plus one tailored to the meeting type), `tasks[]` (`title`, `description`, `timing`, `assigned_by`, `assigned_to`, `task_type`), and `decisions`, `issues`, `risks`, `requirements`, `highlights`, `noteworthy_details` (each `{text, details}`).
  - `list_tasks(created_from?, created_to?, due_from?, due_to?, contains?, meeting_ids?, user_related_only = true, limit = 10, max 200)`: tasks with `meeting_id`, `meeting_title`, `created_at`, `due_date` or `raw_timing`, assignees, `task_type`. Due filters drop tasks without a structured due date.
- Each tool's output schema allows a plain string instead of a list or object. An inaccessible meeting came back as `isError: true` with "Meeting not found or not accessible by the user."
- No transcript or content-search tool exists, and Sembly's article says so explicitly. No rate limits are published.
- Disabling a token, deleting it, or turning MCP off for the workspace makes calls fail. The CLI reports HTTP 401/403 as a rejected token.

## Web app GraphQL (browser path)

This is Sembly's internal API for its own web app. It is undocumented and may change without notice.

- Endpoint: `POST https://webapp.sembly.ai/graphql/`, authenticated only by the session cookie. No CSRF header was sent. The CLI never reads the cookie: it runs a fixed query with a same-origin `fetch` inside a signed-in tab through `bsk evaluate`, and only the JSON response leaves the page.
- `operationName` is required. Without it the server answered `Unknown operation named "<field>"` with `extensions.code: SCHEMA_ERROR`. Errors carry `messages[]` (not `message`).
- Queries the CLI uses (see `scripts/meetings.mjs`):
  - `me { id email fullName }`: the signed-in user, for `--expect-email`.
  - `meetingsPaginated(search, startDate: Date, endDate: Date, participants: [String!], page, perPage, statuses: [MeetingStatuses!], orderBy)`: the web app's search box. `search` matches titles and transcript content. `participants` matches participant names as case-insensitive substrings, and several values must all match; emails and user IDs matched nothing. The app sends `statuses: ["submitted"]` for processed meetings and `orderBy: "-started_at"`. `perPage: 50` worked. Returns `page`, `pages`, `hasNext`, `numObjects`, and meetings with `searchCounter` (apparently the number of hits; unconfirmed).
  - `diarizationItems(meeting: ID!)` plus `meeting(id: ID!)`: the transcript. Each item is one utterance: `startTime`/`endTime` in seconds, `word` (the utterance text, despite its name), `isCrossTalk`, `participant { name user { email } }`, and `secondaryCrossTalkItems` for overlapping speech. A 57-minute meeting had 214 items (~74 KB).
- Meeting pages are `https://webapp.sembly.ai/notes/meeting/<id>` (redirects to `/meeting-notes`) and `/notes/meeting/<id>/transcript`. IDs are integers and match the MCP IDs.
- `workspaceApiSettings` reported `eligible: false` for this workspace. Sembly appears to offer a separate token-based workspace API on some plans (up to 5 tokens, 365-day lifetime, IP allowlist). If it becomes available, prefer it over the browser path; check its documentation first.

### Re-checking the web queries

If a query starts failing, capture what the web app itself sends, in a `bsk` session on the signed-in profile:

```sh
bsk debug start --session <id> --name "sembly api"
# open https://webapp.sembly.ai/notes/meeting/<id>/transcript, or type in the search box
bsk debug requests --session <id> --kind business --url graphql
bsk debug request <request-id> --session <id> --part request    # operationName, query, variables
bsk debug stop --session <id>
```

Update the documents in `scripts/meetings.mjs` to match. Keep them `query` operations: the web client refuses anything else.

Official references:

- [Sembly MCP collection](https://help.sembly.ai/en/collections/21-sembly-mcp)
- [Sembly MCP for Claude Code](https://help.sembly.ai/en/articles/136-sembly-mcp-for-claude-code)
- [Manage Sembly MCP token](https://help.sembly.ai/en/articles/138-manage-sembly-mcp-token)
