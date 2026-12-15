## Setup

- [OAuth client](#1-oauth-client-one-time-per-machine)
- [Credential precedence](#2-credentials)
- [Multiple accounts](#3-multi-account-setup-preferred)
- [Direct authentication](#4-authenticating-directly-fallback)

### 1. OAuth client (one-time, per machine)

Workspace data scopes (Drive, Gmail, …) are blocked for the gcloud default OAuth client. You **must** supply your own OAuth client. Two paths:

- **Desktop OAuth client** — needed for the `gws auth login` browser flow and for `gcloud auth application-default login --client-id-file=...`. Create one in your GCP project: Cloud Console → APIs & Services → Credentials → Create credentials → OAuth client ID → Application type **Desktop app**. Save the JSON to `~/.config/gws/client_secret.json`.
- **Service account with domain-wide delegation** — the right choice for automation in a Workspace org you control. Avoids browser flows entirely and lets you impersonate users.

Hot tip: in a Workspace org, set the OAuth consent screen's User Type to **Internal** to skip Google verification entirely for users in that org.

The OAuth client's GCP project also needs the relevant APIs enabled (Drive, Gmail, etc.). `gws auth setup --dry-run` lists them; `gws auth setup` enables all 22 if you have permission.

### 2. Credentials

`gws` looks for credentials in this order (highest priority first):

| Source | Env var / location | Notes |
|---|---|---|
| Pre-obtained access token | `GOOGLE_WORKSPACE_CLI_TOKEN` | Best for one-off scripts. Tokens expire in ~1h. |
| OAuth credentials JSON | `GOOGLE_WORKSPACE_CLI_CREDENTIALS_FILE` | Path to a stored OAuth credentials file (refresh token included). |
| Encrypted/keyring creds | `~/.config/gws/credentials.enc` | Set up by `gws auth login`. |
| Plain creds | `~/.config/gws/credentials.json` | Fallback storage. |

`GOOGLE_WORKSPACE_CLI_CLIENT_ID` + `GOOGLE_WORKSPACE_CLI_CLIENT_SECRET` env vars can replace `~/.config/gws/client_secret.json`.

### 3. Multi-Account Setup (Preferred)

Use the bundled helper when more than one Google account may be involved, or whenever repeatable account selection matters. It follows the same alias-map pattern as the Slack and Asana skills, but stores Google OAuth refresh credentials in per-account files instead of putting secrets directly in an environment variable.

Helper path:

```bash
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs --help
```

The helper reads account aliases from `~/.config/gws/accounts.json` by default. `enroll` creates or updates that file automatically. You can also override configuration with `GOOGLE_WORKSPACE_ACCOUNTS`:

```bash
export GOOGLE_WORKSPACE_ACCOUNTS='{
  "sim": {
    "email": "simoncorcos.ing@gmail.com",
    "credentialsFile": "~/.config/gws/accounts/sim.json"
  },
  "work": {
    "email": "you@example.com",
    "credentialsFile": "~/.config/gws/accounts/work.json"
  }
}'
```

Optionally set a shell/session default:

```bash
export GOOGLE_WORKSPACE_ACCOUNT=sim
```

Account resolution order:

1. `--account <alias>` if supplied.
2. `GOOGLE_WORKSPACE_ACCOUNT` if set.
3. The only configured account, if exactly one exists.
4. Otherwise fail with `GOOGLE_WORKSPACE_ACCOUNT_AMBIGUOUS` and list aliases.

Enroll an account once:

```bash
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs enroll \
  --account sim \
  --email simoncorcos.ing@gmail.com
```

This writes:

- Per-account OAuth credentials: `~/.config/gws/accounts/sim.json`
- Non-secret alias metadata: `~/.config/gws/accounts.json`

By default, `enroll` requests identity, Drive, Sheets, and Gmail readonly scopes:

```text
openid,email,profile,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/userinfo.profile,https://www.googleapis.com/auth/drive,https://www.googleapis.com/auth/spreadsheets,https://www.googleapis.com/auth/gmail.readonly
```

Override scopes only when a task needs less or more access:

```bash
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs enroll \
  --account sim \
  --scopes openid,email,profile,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/drive.readonly
```

Validate an account:

```bash
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs whoami --account sim
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs status --account sim
```

Run arbitrary `gws` commands with a selected account:

```bash
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs run --account sim -- \
  drive files list --params '{"pageSize":10,"fields":"files(id,name,mimeType)"}'
```

Print shell exports for a resolved account when a longer manual session is easier:

```bash
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs env --account sim
```

Security notes:

- `enroll` writes credentials to `~/.config/gws/accounts/<alias>.json` with `0600` file permissions.
- `enroll` writes alias metadata to `~/.config/gws/accounts.json`; this file stores credential paths and optional emails, not OAuth refresh tokens.
- Do not print or paste unmasked exported credential JSON into chat, logs, commits, or docs.
- If scopes are missing, re-run `enroll` for the same alias with the required scopes; this refreshes the per-account file.

### 4. Authenticating Directly (Fallback)

#### Path A — gws OAuth login (best for repeated use, refresh token is cached)

```bash
mkdir -p ~/.config/gws
cp /path/to/client_secret_DESKTOP.json ~/.config/gws/client_secret.json
npx --yes @googleworkspace/cli auth login --services drive   # narrow to needed services
# Browser opens. After consent, refresh token is cached.
npx --yes @googleworkspace/cli auth status
```

`--services` accepts comma-separated names (e.g. `drive,gmail,sheets`). Without it, the consent screen shows the full scope list. Use `--readonly` for read-only scopes. This path uses the single global `gws` credential slot; prefer the multi-account helper above for repeat work.

#### Path B — Reuse gcloud ADC (no second browser flow)

If the user already has gcloud, get a Drive-scoped ADC and pass the access token to `gws`:

```bash
# Use a Desktop OAuth client (Internal/External app type works) — gcloud's default client cannot get Drive scope
gcloud auth application-default login \
  --client-id-file=/path/to/client_secret_DESKTOP.json \
  --scopes=openid,https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/drive,https://www.googleapis.com/auth/userinfo.email
# Then for every gws command:
export GOOGLE_WORKSPACE_CLI_TOKEN="$(gcloud auth application-default print-access-token)"
```

Notes:

- `cloud-platform` scope is required by `application-default login` — include it.
- Don't pass `--no-launch-browser` together with `--client-id-file` (gcloud rejects it; use `--no-browser` only for cross-machine flows).
- Tokens expire ~1h. For longer sessions re-run `print-access-token` and re-export.

#### Path C — Service account (automation, no browser)

```bash
# Service account with DWD authorized in Workspace Admin → Security → API controls
gcloud auth activate-service-account --key-file=/path/to/sa.json
# `gws` does not natively impersonate users; for Drive shared drives where the user is a member, use Path B with that user's ADC.
```

For full DWD-based impersonation, use `googleapis` Node SDK directly (this skill doesn't ship a wrapper).
