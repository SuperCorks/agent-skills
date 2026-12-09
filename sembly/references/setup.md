# Sembly setup

## MCP token

Sembly's MCP access is available on Pro, Max, and Enterprise plans, and it is off until a workspace admin turns it on: **Settings → Notes → Automations → MCP Access → Allow workspace users to use MCP**. The same page lists every member's token with its last use and per-tool call counts.

Each user creates their own token in the web app under **My Automations → MCP → Create token** (`https://webapp.sembly.ai`, or `https://webapp-eu.sembly.ai` for EU accounts). The token starts with `smcp_`, is shown once, and grants read-only access to every meeting the user can open. Sembly shows only its last six characters afterward.

Use the existing token when one is already stored. **Regenerate** issues a new token and deletes the old one with its usage history, which breaks every other client that uses it, so never regenerate as routine setup. Creating a token is non-destructive setup, but the value appears only in the browser dialog: let the user copy it into a secret-input card rather than reading it off the page yourself.

Store a token through stdin, never as an argv value, in shell history, in a committed `.env`, or in skill files. `auth store` checks the token against the MCP server before saving it:

```sh
# The input producer must supply the token without printing it, such as a secret-input
# card that delivers a file: node scripts/sembly.mjs auth store --stdin --account <label> < "$file"
<secure-input-producer> | node scripts/sembly.mjs auth store --stdin --account person@example.com
```

The label is the Keychain account name, conventionally the Sembly account email. `auth store` uses `/usr/bin/security -i` with the secret on stdin and reads the saved value back to confirm it. This is macOS-only. On other systems, provide `SEMBLY_MCP_TOKEN` through the process environment or a secret manager.

Verify the installed skill:

```sh
node scripts/sembly.mjs verify
node scripts/sembly.mjs verify --account person@example.com --web --browser <bsk-instance-id> --expect-email person@example.com
```

If `SEMBLY_MCP_TOKEN` overrides the intended Keychain entry, pass `--account` or run with `env -u SEMBLY_MCP_TOKEN`. Never print the variable to diagnose authentication.

EU accounts: pass `--region eu`. It uses `https://mcp-eu.sembly.ai/mcp` and `https://webapp-eu.sembly.ai`, as Sembly's docs list them. These were not tested against a live EU account.

## Browser path

`search` and `transcript` need the BrowserSkill CLI (`bsk`) and its extension in a Chrome or Brave profile that is signed in to Sembly. The `web-computer-use` skill covers resolving the profile's instance ID, reservations, and sign-in handoffs. Installing the extension in a profile is the user's step; do not install it yourself.

New global skills are normally discovered in a new agent session. Keep repository source free of personal account details and credentials.

Official sources:

- [Activate Sembly MCP](https://help.sembly.ai/en/articles/137-activate-sembly-mcp)
- [Manage Sembly MCP token](https://help.sembly.ai/en/articles/138-manage-sembly-mcp-token)
- [Configure Sembly MCP Server](https://help.sembly.ai/en/articles/139-configure-sembly-mcp-server)
- [Sembly MCP for Claude Code](https://help.sembly.ai/en/articles/136-sembly-mcp-for-claude-code)
