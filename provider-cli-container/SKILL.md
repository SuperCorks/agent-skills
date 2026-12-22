---
name: provider-cli-container
description: Design, initialize, operate, and validate a short-lived Dev Container used only for pinned provider CLIs and project-scoped cloud accounts. Use when a repository needs isolated access to services such as Vercel, EAS, hosted Supabase, PostHog, Google Cloud, Google Workspace, or GitHub; when migrating provider credentials away from host-global profiles; when deciding whether work belongs in the provider container, a purpose-built test runner, or the host toolchain; or when troubleshooting an existing provider CLI gateway.
---

# Provider CLI Container

Treat the container as an account and CLI-version boundary, not as the project's development environment. Keep its lifecycle short, its command surface allowlisted, and its persisted state limited to provider configuration.

Assign one intended identity per provider to each project container. Use native CLI authentication and the project-specific config volume. Do not install an account switcher such as `gswitch`; account switching solves the host-global problem that the container boundary already solves. Use another project container or config volume when another identity is required.

## Choose the execution lane

| Work | Lane |
| --- | --- |
| Hosted provider inspection or mutation through pinned CLIs | Provider CLI container |
| Project dependencies, builds, lint, unit tests, repository scripts, or local development | Host or current agent host image |
| Local databases, browsers, or integration/e2e services | Host or a purpose-built, self-cleaning runner |
| Xcode, CocoaPods, Gradle, Android SDK, ADB, simulators, emulators, devices, or native UI automation | Native host toolchain |

Never add a Docker socket, Docker-in-Docker, browsers, local databases, project dependency volumes, or native SDKs merely to make the provider container more convenient. Create a separate runner when a workflow genuinely needs those capabilities.

## Initialize a new project

1. Inventory the exact provider CLIs, accounts, organizations, projects, and repositories the project needs. Prefer the smallest provider set. If GitHub is included, [choose how to authenticate](#choose-github-authentication) before starting a login.
2. Choose a lowercase command name such as `acme-dev`. Keep it project-specific so host commands cannot silently address the wrong repository.
3. From this skill directory, render the starter scaffold into a project that does not already have `.devcontainer/`:

   ```sh
   python3 scripts/init_provider_cli.py \
     --project-root /absolute/path/to/project \
     --project-name "Acme" \
     --command acme-dev
   ```

   Use `--dry-run` first when reviewing the destination. The initializer refuses to overwrite an existing `.devcontainer/`; merge manually after inspecting both configurations.
4. Read [design-and-customization.md](references/design-and-customization.md). Remove unused CLIs and wrapper cases, update the retained version pins and binary checksums, and set explicit target guards in the `Dockerfile` `ENV` block.
5. Customize the generated `.devcontainer/secrets.env.example` with key names only. Keep real values in ignored `secrets.env` with mode `600`.
6. Run the generated lifecycle test, install the host command, and inspect the doctor output. The first gateway call builds the image:

   ```sh
   bash .devcontainer/tests/<command>.test.sh
   bash .devcontainer/install-host-command.sh
   <command> doctor
   ```

7. Add a short mandatory trigger to the repository's agent instructions so provider tasks load this skill or the project-specific runbook before running cloud commands.

The scaffold intentionally includes a common provider set as a starting point. Initialization is not complete until unused providers are removed and every retained mutation target can be verified.

## Use an existing gateway

1. Read the repository's `.devcontainer/README.md` and agent instructions for its command name, providers, accounts, and target guards.
2. Prefer the current worktree's checked-in host gateway over a global symlink:

   ```sh
   project_root="$(git rev-parse --show-toplevel)"
   provider_gateway="${project_root}/.devcontainer/bin/<command>-host"
   ```

3. Run `"${provider_gateway}" doctor` only when the task needs provider access.
4. Before mutations, run the provider's read-only identity and target checks. Do not infer identity from a browser session or host-global CLI profile.
5. Execute the requested allowlisted provider command through the gateway. Never expose tokens or raw credential output.
6. Verify the resulting state with the smallest read-only command that proves success.

If the wrapper rejects an arbitrary command, interactive shell, or local-service operation, reroute the work to the correct lane instead of weakening the guard.

## Classify configuration values: secret or plain

Many tools keep two kinds of value: a write-only or access-controlled **secret**, and a readable **plain variable**. Hide only what must be hidden. Real secrets such as passwords and tokens go in secret storage. Everything else stays plain, because a hidden value can't be read back, so nobody can QA or audit where an environment points. For example, a production app's sign-in endpoints were stored as secrets and pointed at a test store for months without anyone being able to see it. Every time you add, update, or review a value, decide which kind it is:

- **Secret:** anything that grants access or signs something: API keys, access and refresh tokens, passwords, client secrets, signing and webhook secrets, cookie/session secrets, private keys, and connection strings that embed credentials.
- **Plain:** configuration that is public or harmless on its own: URLs and endpoints, domains and hostnames, public OAuth client IDs, store/project/account IDs, sender addresses, feature flags, and mode switches. Plain values can be read back later, so an audit can see where an environment actually points.

Where each kind lives:

| Tool | Secret | Plain |
| --- | --- | --- |
| Vercel | Sensitive env var | Non-sensitive env var (`vercel env add NAME <env> --value … --no-sensitive`) |
| GitHub Actions | Secret (`gh secret set`) | Variable (`gh variable set`), read as `vars.NAME` |
| Google Cloud | Secret Manager secret, mounted or referenced at runtime | Plain env var on the service or job (Cloud Run, Functions, App Engine) |
| AWS | Secrets Manager or SSM `SecureString` | SSM `String` parameter or plain env var |
| EAS / Expo | `secret` or `sensitive` visibility | `plaintext` visibility |
| Netlify, Supabase, Doppler, and similar | Their secret or masked type | Their plain variable or config type |

Use the same rule for any other tool that makes this distinction. Code must read each value from the matching place. For example, a GitHub workflow reads `vars.NAME` for a variable and `secrets.NAME` for a secret, so update the code in the same change when you move a value.

A secret usually cannot be read back, so changing its kind means re-adding it with a value you know. On Vercel, `env add --force --no-sensitive` over an existing Sensitive variable can print "Non-sensitive" and still leave it Sensitive. Remove it with `env rm NAME <env>` and add it again, then confirm the type with `env ls`. When the only copy of a non-secret value is an unreadable secret, a short-lived, token-gated endpoint that returns just those named non-secret values works well. Deploy it, read the values, then revert it and delete the token. Never guess a value you cannot read. Prove it from live behaviour or the source system first, and leave it unchanged when you can't. Treat a non-secret stored as a secret as a defect to fix, not a safe default. When you notice the reverse mistake, a real secret stored as plain, report it. Don't change values that an integration manages (for example Neon's database variables on Vercel) without checking how that integration syncs them.

## Choose GitHub authentication

When one GitHub account will be used across many projects or containers, **recommend a fine-grained personal access token (PAT) first**. Offer the same option if signing in to one project keeps signing another out. [GitHub limits OAuth tokens](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/token-expiration-and-revocation#token-revoked-due-to-excess-of-tokens-for-an-oauth-app-with-the-same-scope) to 10 per user, app, and set of scopes. A new `gh auth login` can revoke another project's token once that limit is reached. Commands that reuse the project's saved login need no new token.

- **PAT** — Limit the token to the repositories and permissions this project needs. Set `GH_TOKEN` in the project's ignored `.devcontainer/secrets.env` (mode `600`). [GitHub CLI uses it in preference to stored credentials](https://cli.github.com/manual/gh_help_environment), so skip `gh auth login`. [Fine-grained tokens can't call GitHub's Checks API](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens#fine-grained-personal-access-tokens-limitations), so `gh pr checks` returns 403 whatever their permissions. Read `gh run view` or the CI provider instead. Don't switch to `gh auth login`.
- **Interactive login** — Keep this option available if the user prefers it or a fine-grained PAT cannot cover the work. Omit `GH_TOKEN` and run `<command> gh auth login` once per project config volume.

## Handle credentials and lifecycle

- Prefer project- or organization-scoped tokens and robot users over personal broad-scope credentials.
- Use native login and status commands such as `gcloud auth login`, `gcloud auth application-default login`, `gws auth login`, and `gws auth status`. Force the intended account and project on guarded commands when the CLI supports it.
- Load only the selected provider's credential variables into a command.
- Persist interactive CLI configuration in one project-specific named volume; do not persist dependency or database state.
- Remove the config volume only for an explicit login reset. Explain that it signs out the project's stored provider accounts.
- Run each gateway command in its own `docker run --rm` container from an image tagged by a hash of the `Dockerfile`, built on the Docker host's native architecture only when that tag is missing. Do not start containers through the Dev Containers CLI per command; keep `devcontainer.json` for editors only.
- Serialize every gateway command that can change provider configuration or state per worktree, so two agents cannot race on the same configuration. Let commands confirmed to be read-only, such as `doctor` or CI status inspection, run concurrently.
