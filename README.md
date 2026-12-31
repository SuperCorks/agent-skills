# Agent Skills

A collection of AI agent skills for GitHub Copilot and other AI assistants.

## References
- https://code.claude.com/docs/en/skills
- https://docs.github.com/en/copilot/concepts/agents/about-agent-skills
- https://developers.openai.com/codex/skills

## Validate a contribution

Use Node.js 20+ and run these commands from the full source checkout. The validator is a development dependency. Installed skills need no extra packages.

```bash
npm ci --ignore-scripts
npm run validate                       # all top-level skill bundles
npm run validate -- kernel             # one or more catalog folder names
npm run validate:changed               # staged, unstaged and new files since HEAD
npm run validate:changed -- --base origin/main
npm run validate -- --folder /path/to/candidate  # one external folder, no scripts executed
npm test                               # validator regression tests
```

Use the skill creator's quick check during authoring, then validate the complete folder. Run the skill's own tests and try the relevant workflow before publishing. For third-party imports, also review provenance, license, scripts and permissions. Static analysis cannot establish that a skill works or is safe.

The [Skillland validator](https://github.com/skillland-io/skill-validator) runs locally. The catalog uses Git paths, including untracked files that Git would add. Keep local secrets outside skill folders. The standalone folder check reads the supplied bundle, including ignored files, and skips Git metadata, dependencies and symlinks. Use a clean source copy.

- Pull requests and pushes to `main` run the full check. Skillland errors and missing bundled links fail the job. Review credential findings privately, remove real secrets and use clear placeholders in examples. A deleted manifest also fails when other tracked files remain in its folder.
- The catalog also checks relative links, images and link definitions in bundled Markdown files (`.md`, `.mdx`, `.markdown`, up to 200,000 bytes each). Paths resolve from the file containing the link. A missing target inside the skill fails validation at the source file and line. Put example links in inline code or fenced code blocks. The check skips external URLs and does not verify heading anchors.
- Links to sibling skills are warnings because selective installs can omit them. Verify the dependency is available or provide a fallback. Description, length and other suggestions are guidance. No grade threshold applies.
- Use `npm run --silent validate -- --json` for scores and rule IDs without source excerpts. Exit codes are 0 for success, 1 for findings that need resolution and 2 for invocation or tooling errors. Review rule changes and rerun the catalog when updating the pinned dependency.
- For an optional local diagnostic, `npm run validate:installed` uses Skillland's native discovery for Claude, Agents, Codex and Cursor. It can include unrelated skills and print source excerpts. Use `--folder` with the catalog command for a specific profile's skill. Never upload private output.

## Available Skills

| Skill | Description |
|-------|-------------|
| [address-pr-comments](address-pr-comments) | Address PR review comments from automated and human reviewers |
| [agent-conductor](agent-conductor) | Conduct a task from a Fable or GPT-6.2 Astra master thread: plan, dispatch Opus 5 / Sol workers, wait on events, verify through reviewers |
| [agent-hooks](agent-hooks) | Test and configure PreToolUse hooks for Codex, Claude Code and Antigravity, starting with email send authorization |
| [agent-orchestrator](agent-orchestrator) | Launch awaited Codex, Claude, OpenCode, and Antigravity worker runs with setup, auth checks, and captured handoffs |
| [agent-thread-reader](agent-thread-reader) | Resolve T3 Cork thread deep links and read local T3 Code, Codex, Copilot, and Claude Code thread history |
| [ai-memory-context](ai-memory-context) | Configure and use ai-memory for cross-session decisions, rationale, handoffs, and project continuity |
| [ai-seo](ai-seo) | Get cited and recommended in AI answers (ChatGPT, Perplexity, AI Overviews): AEO, GEO, and agent-readable pages (vendored from Corey Haines; see its UPSTREAM.md) |
| [architect-planning](architect-planning) | Problem framing and decision-complete implementation planning before code changes |
| [asana-reader](asana-reader) | Read Asana tasks by URL, ID, or name search, and list a project's changed tasks and new comments, with multi-account support |
| [asana-writer](asana-writer) | Create and update Asana work items and project organization with multi-account support |
| [aso](aso) | Audit and improve an App Store or Google Play listing: title, keywords, screenshots, ratings, and competitors (vendored from Corey Haines; see its UPSTREAM.md) |
| [audio-summary](audio-summary) | Create and publish narrated summaries of the current task or latest output (synthesis via generate-audio) |
| [boulevard](boulevard) | Query Boulevard APIs, discover availability, book sandbox appointments, and compare or sync services/packages |
| [browser-profile-sync](browser-profile-sync) | Merge Chromium bookmarks and mirror local cookie databases across Chrome, Brave, and Comet on macOS |
| [browser-skill](browser-skill) | Drive the logged-in Chromium browser through the BrowserSkill `bsk` CLI or MCP server (vendored from bsk; see its UPSTREAM.md) |
| [bug-diagnosis](bug-diagnosis) | Diagnose bugs, flaky failures, and performance regressions to an evidence-backed cause without implicitly implementing a fix |
| [candidate-bakeoff](candidate-bakeoff) | Give N candidates (including Claude vs Codex) one brief, judge them against a hidden rubric, and graft the best parts onto one base; blind-test skill or prompt variants |
| [catch-me-up](catch-me-up) | Get back into an old agent thread: read its Kernel task or Track and everything since, then say where it stands and the one next step, without changing anything (adapted from tstack; see its UPSTREAM.md) |
| [change-explainer](change-explainer) | Create evidence-grounded HTML walkthroughs that teach how a bounded code change works |
| [change-impact-audit](change-impact-audit) | Audit a code change's blast radius and test the assumptions that keep it safe |
| [chrome-extensions](chrome-extensions) | Build Manifest V3 Chrome extensions and prepare Chrome Web Store listings (vendored from Google Chrome; see its UPSTREAM.md) |
| [claim-audit](claim-audit) | Check every claim in a report, draft, copy, or script against sources opened this session before it is shared, with an independent check before a first share |
| [client-workspace-setup](client-workspace-setup) | Set up or audit a client workspace across the Mac, the remote host, T3 Code, Codex, Chrome, provider gateways, and Kernel |
| [code-simplifier](code-simplifier) | Behavior-preserving refactor workflow for reducing complexity and improving readability |
| [codebase-explorer](codebase-explorer) | Read-only architecture mapping and execution tracing for unfamiliar or complex codebases |
| [codebase-simplification-audit](codebase-simplification-audit) | Audit a codebase or bounded subsystem for material structural simplifications without changing it |
| [copy-editing](copy-editing) | Edit, tighten, or refresh existing copy with seven sweeps and AI-tell removal, without rewriting it (vendored from Corey Haines; see its UPSTREAM.md) |
| [copywriting](copywriting) | Write or rewrite homepage, landing, pricing, and feature copy with supportable claims and no AI tells (vendored from Corey Haines; see its UPSTREAM.md) |
| [cro](cro) | Find why a page or form is not converting and what to change first, ranked by impact (vendored from Corey Haines; see its UPSTREAM.md) |
| [decision-rationale-research](decision-rationale-research) | Research why a technical or product decision was made and report evidence, competing explanations, and confidence |
| [describe-image](describe-image) | Generate a short text description of an image file using AI |
| [design-system-audit](design-system-audit) | Audit design-system foundations, component usage, documentation, and design/code drift with prioritized evidence |
| [docs-maintainer](docs-maintainer) | Update user-facing documentation to match implemented behavior |
| [domain-modeling](domain-modeling) | Clarify canonical domain vocabulary, concepts, invariants, and boundaries, with durable ADR updates when warranted |
| [explainer-video](explainer-video) | Make a narrated, animated explainer MP4 of a system, codebase, product, or process with Remotion scenes timed to the narration (voice via generate-audio) |
| [expo-eas-release](expo-eas-release) | Decide OTA update vs new binary for an Expo app by comparing its native fingerprint and runtime with the builds users run, with release builds and permission checks |
| [feature-dev](feature-dev) | Staged workflow for robust feature development from discovery through delivery |
| [fireflies](fireflies) | Search Fireflies meetings and read or export transcripts, summaries, and action items using an API key |
| [frontend-design](frontend-design) | Build and review accessible web interfaces that inherit existing design systems and page patterns, with exploration for new products or requested redesigns, accent-color and composition rules, and tested motion and feedback rules (web and native) |
| [full-send](full-send) | Take a change to a merged PR unattended: prove it, review it, file it, babysit it, and merge it from the latest base (adapted from tstack; see its UPSTREAM.md) |
| [full-stop](full-stop) | Same as full-send, but stop with the PR ready for the user to merge (adapted from tstack; see its UPSTREAM.md) |
| [generate-audio](generate-audio) | Turn text into spoken MP3 or WAV audio with local Voxtral TTS, falling back to Speechify |
| [git-workflow-gates](git-workflow-gates) | Branch-state checks and post-documentation PR gate workflow for multi-repo workspaces |
| [github-pr-formatting](github-pr-formatting) | Open clean PRs with short reviewer briefings and post correctly formatted comments/bodies |
| [godaddy](godaddy) | Manage GoDaddy domains and DNS records with multi-account API credentials |
| [google-ads](google-ads) | Audit and fix Google Ads conversion tracking, goals, campaign setup, and reporting, with read-only data access through the UI, Scripts Preview, or the API (client notes stay in a git-ignored local file) |
| [google-workspace](google-workspace) | Operate Drive, Gmail, Calendar, Sheets, Docs, etc. via the `@googleworkspace/cli` (`gws`) npm package |
| [graphify-context](graphify-context) | Use Graphify safely for architecture, dependency, call-flow, SQL, and other multi-hop codebase questions |
| [gtm-manager](gtm-manager) | Manage Google Tag Manager containers, tags, triggers, and variables |
| [hop-studies-staging-refresh](hop-studies-staging-refresh) | Refresh HOP Studies staging from existing production dumps and files with guarded automation and recovery |
| [html-plan](html-plan) | Create reviewable HTML planning artifacts for implementation, QA, rollout, design, data, compliance, architecture, and handoff work (rendered with html-report-builder) |
| [html-report-builder](html-report-builder) | Build, validate, and publish self-contained HTML plans, findings reports, stakeholder briefs, and slide decks from a shared component library, with a local point-and-click AI editor |
| [implementation-executor](implementation-executor) | Execute an approved implementation plan with focused changes and validation |
| [iterable](iterable) | Read Iterable profiles, profile fields, list users, and user events with multi-account support |
| [kernel](kernel) | Read and manage Kernel tasks, time tracking, calendar events, Inbox review, and work summaries through the Kernel Agent API |
| [kernel-catchup](kernel-catchup) | Reconcile a client's sources and Inbox, review task states, track grouping and parallel work, then apply only approved changes from one numbered proposal |
| [kernel-time-drafts](kernel-time-drafts) | Reconstruct past work into Kernel bulk time drafts, or consolidate fragmented draft entries into reviewable blocks while preserving reviewed dates |
| [linear](linear) | Read and manage Linear issues and projects, discover workflow metadata, and draft or explicitly post comments with multi-account support |
| [log-bug](log-bug) | Automatically capture reported bugs from conversations and shared messages in a private local log, then find them by project, text or ID |
| [lovable-workflow](lovable-workflow) | Safely modify, validate, synchronize, and release Lovable-managed projects |
| [marketing-psychology](marketing-psychology) | Apply buyer psychology and mental models to marketing, and check whether a persuasion tactic is honest (vendored from Corey Haines; see its UPSTREAM.md) |
| [meta-ads](meta-ads) | Audit and fix Meta Pixel and Conversions API events, event blocking on health datasets, Lead Ads, optimization and campaign setup, and reporting (client notes stay in a git-ignored local file) |
| [merge-conflict-resolution](merge-conflict-resolution) | Resolve active Git merge, rebase, or cherry-pick conflicts by preserving both sides' intended behavior |
| [modern-web-guidance](modern-web-guidance) | Search and apply curated modern HTML, CSS, and client-side JS guidance with Baseline-aware fallbacks (vendored from Google Chrome; see its UPSTREAM.md) |
| [moonshot](moonshot) | Chase a deliberately unreasonable, measurable target: build the bench first, iterate across models, and distill the exploratory win into small PRs; also writes such prompts |
| [my-voice](my-voice) | Draft in the user's writing voice and build or update a private local profile from sources they choose |
| [pastel](pastel) | Read Pastel canvases and comments, run feedback rounds with before/after screenshot reports for Kernel tasks, set comment statuses, and start new versions |
| [plan-review](plan-review) | Review a plan before implementation with four reviewers: alignment with the ask and its context, fact-check and assumptions, edge cases and docs impact, current best practices and UX |
| [posthog](posthog) | Analyze PostHog data and manage product tooling with multi-account support |
| [pr-babysit](pr-babysit) | Drive a PR to merge-ready: conflicts, review threads, and CI failures fixed one at a time, without force-pushing or merging |
| [pr-review-guidelines](pr-review-guidelines) | Code review rubric focused on correctness, maintainability, consistency, and evidence-backed gates |
| [pre-pr-review](pre-pr-review) | Run parallel correctness and maintainability reviewers before a PR, merge their findings, apply accepted fixes, and loop with stop rules |
| [product-marketing](product-marketing) | Create or update the product marketing context doc (.agents/product-marketing.md) the marketing skills read first (vendored from Corey Haines; see its UPSTREAM.md) |
| [programmatic-seo](programmatic-seo) | Plan and check templated SEO page sets ("X for Y", comparisons, directories) so each page is useful, not thin (vendored from Corey Haines; see its UPSTREAM.md) |
| [project-verification-bootstrap](project-verification-bootstrap) | Create a project-local verification skill for launching and exercising real application paths with evidence and cleanup |
| [provider-cli-container](provider-cli-container) | Initialize and operate isolated, pinned provider CLI containers with project-scoped account guards |
| [publish-artifacts](publish-artifacts) | Publish generated artifacts to an existing public Google Cloud Storage bucket and return verified URLs |
| [react-best-practices](react-best-practices) | React and Next.js performance rules ranked by impact (vendored from Vercel; see its UPSTREAM.md) |
| [remote-hosts](remote-hosts) | Connect to and operate persistent remote coding workspaces over SSH |
| [requirements-interview](requirements-interview) | Clarify consequential requirements through focused questions, context-first synthesis, and evidence provenance |
| [security-guidance](security-guidance) | Security review checklist for common vulnerabilities with severity and confidence reporting |
| [sembly](sembly) | Search Sembly meetings by title or spoken content, read minutes, key items, and tasks through the MCP token, and export timestamped transcripts from the signed-in web app |
| [serena-context](serena-context) | Use Serena for exact semantic code retrieval, references, diagnostics, and worktree-safe project switching |
| [session-reflect](session-reflect) | Review a session transcript with parallel reviewers and propose approved, durable edits to skills or agent rules |
| [shopify-app-store-submission](shopify-app-store-submission) | Get a public Shopify app through App Store review: distribution choice, reviewer-proof install and demo paths, admin editor design (save bar and live preview), listing and automated checks, screencast, and paused reviews |
| [skills-browser](skills-browser) | Find useful Agent Skills in curated public skill repositories for a user query |
| [skills-installer](skills-installer) | Install, update, list, or remove skills and subagents with the installer CLI in non-interactive mode |
| [slack-reader](slack-reader) | Read Slack messages by permalink URL, including thread replies and resolved user mentions |
| [test-engineer](test-engineer) | Baseline-first testing and user-story journeys, including commonly missed variants (own device, real data, staff tools, cold caches, release builds) and data, config, and translation releases |
| [travel-dashboard](travel-dashboard) | Plan trips and build or refresh installable private and companion travel dashboards |
| [typesafe-ai](typesafe-ai) | Build AI-powered software with TypeSafe typed judgments, probabilities, and composable decision primitives |
| [use-spark](use-spark) | Read Spark email, calendar, contacts, and team data through the `spark` CLI (vendored from Spark; see its UPSTREAM.md) |
| [vidapp](vidapp) | Query VidApp analytics, purchases, watch history, user tags, collections, and OpenAPI docs |
| [vimeo-ott](vimeo-ott) | Query Vimeo OTT products, customers, videos, live events, browse rows, and analytics |
| [web-computer-use](web-computer-use) | Coordinate BrowserSkill (`bsk`) for Claude sessions, named Chrome/Brave plugin connections, Keeper authentication, and browser reservations, with an optional robot status extension and task timers |
| [work-breakdown](work-breakdown) | Turn approved plans into vertical, independently verifiable work items with dependencies and acceptance criteria |
| [work-report](work-report) | Report what happened on a project over a date range from GitHub, Kernel, Slack, and local agent threads |

## Installation

### Option 1: Interactive installer (recommended)

Use the `@supercorks/skills-installer` CLI to interactively select and install skills:

Installer repository: [supercorks/agent-skills-installer](https://github.com/supercorks/agent-skills-installer)

```bash
npx @supercorks/skills-installer
```

If you run into issues with `npx` resolving the executable, use the explicit form:

```bash
npx --package=@supercorks/skills-installer skills-installer install
```

This will:
1. Let you choose global or local installation paths for Copilot, Codex, and Claude
2. Optionally add the path to `.gitignore`
3. Let you select which skills to install via checkboxes, once for all selected install paths
4. Sparse-clone only the selected skills into each selected path

Common skill targets include:

| Harness | Local | Global |
|---------|-------|--------|
| Copilot/Codex | `.agents/skills/` | `~/.agents/skills/` |
| Claude | `.claude/skills/` | `~/.claude/skills/` |

### Option 2: Clone specific skills manually

Use Git sparse-checkout to clone only the skills you need:

```bash
# Clone the repo without checking out files
git clone --filter=blob:none --sparse https://github.com/supercorks/agent-skills.git .agents/skills
cd .agents/skills

# Checkout only the skills you need
git sparse-checkout set address-pr-comments boulevard describe-image gtm-manager skills-browser
```

### Option 3: Copy skills to your project

Copy the skill folder to your project's `.agents/skills/` directory:

```bash
# From a cloned agent-skills repo
cp -r address-pr-comments /path/to/your/project/.agents/skills/
```

## Updating Skills

If you installed using sparse-checkout (Option 1 or 2):

```bash
cd .agents/skills  # or wherever you installed
git pull
```

## Skill Structure

Each skill follows this structure:

```
skill-name/
├── SKILL.md          # Main skill documentation (read by AI)
├── package.json      # Optional helper script manifest
├── sources.json      # Optional data/config used by helper scripts
├── lib/              # Optional shared utilities
└── scripts/          # Supporting scripts and tools
    └── *.js          # Individual command scripts
```

## Adding Skills to Your Project

1. Install skills to the local or global folder your AI tool reads
2. The AI agent will automatically discover and use skills from this location
3. Each skill's `SKILL.md` contains the instructions the AI follows

## License

MIT

Some skills adapt or vendor third-party material (MIT, or Apache-2.0 for `modern-web-guidance` and `chrome-extensions`); each such skill has an `UPSTREAM.md`. Several review, planning, testing, and diagnosis rules are adapted from [cursor/plugins](https://github.com/cursor/plugins) (pstack © 2026 Lauren Tan; thermos and cursor-team-kit © 2026 Cursor) and [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) (© 2026 DietrichGebert), all MIT. The evidence and coverage rules in `codebase-simplification-audit` adapt ideas from [Astro-Han/skills](https://github.com/Astro-Han/skills), the `simplify-codebase` skill in [tt-a1i/archify](https://github.com/tt-a1i/archify) and [mattpocock/skills](https://github.com/mattpocock/skills) (all MIT), and petekp's `simplicity-audit` skill (MIT per its frontmatter). The marketing skills (`copywriting`, `copy-editing`, `cro`, `ai-seo`, `programmatic-seo`, `marketing-psychology`, `product-marketing`, `aso`) are vendored from [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) (© 2025 Corey Haines, MIT). `modern-web-guidance` and `chrome-extensions` are vendored from [GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance) (Apache-2.0).
