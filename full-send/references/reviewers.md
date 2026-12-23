## Reviewers

When you run `pre-pr-review`, these reviewers replace its two reviewers on the session's model and its optional third. Its lenses, prompt, lead judgment, and stop rules stay; the pass rules below replace its loop.

- **Astra:** GPT-6.3 Astra (`gpt-6.3-astra`) at `xhigh` reasoning. Every pass.
- **Fable:** Claude Fable 5.2 (`claude-fable-5-2`) at `xhigh` effort. Pass 1.
- **Neon:** Gemini 4 Neon (`gemini-4-neon`) at `xhigh` thought level. Pass 1, only when the diff touches authentication, deletion, payments or pricing, migrations, personal data, or bulk data writes (a high-risk diff).

Use the workflow split in `pre-pr-review` step 2. Give Astra the main changed journey and Fable the highest-risk adjacent workflow outside Astra's assignment. Give Neon another high-risk path or an independent check of a critical outcome. Each reviewer still reads both lens files (correctness and quality), tags each finding with its lens and follows the read-only and nit rules.

On later passes, divide the fix among the reviewers selected for that pass. If only Astra runs, give it both the fix and the affected consumer. When a pass closes, cover missing paths yourself under `pre-pr-review` step 4, including any assigned to a skipped or late reviewer.

**Passes:**

- **Pass 1** reviews the whole branch diff with every reviewer above, launched in parallel.
- **Close a pass** once Astra and one other reviewer have reported, or when every launched reviewer has. A wake before then gets no work and no message. Read a late reviewer's findings if they land before your fixes are done; then stop it.
- **Later passes** run only when an accepted fix changed behavior. They review the fix delta, not the branch, with Astra plus each reviewer who raised a finding you fixed. Fixes that only touch copy, comments, docs, tests, or dead code get their tests and no new pass.
- **Cap:** two passes. A high-risk diff can take up to three, and its later passes may review the whole branch again when the fixes reach beyond the lines that were flagged.

**Usage limits and failures:** if a reviewer's provider hits a usage limit, is not signed in, is unavailable, or the run fails, skip that reviewer for this pass and move on. Do not wait for the limit to reset, retry, or substitute another model. Close the pass on the reviewers that report. If none can, review the diff yourself through both lenses, as `pre-pr-review` does without sub-agents. Say in the report which reviewers were skipped and why.

**Never fast mode, never a substitute.** No reviewer may run in fast mode or on another model. Native sub-agents can inherit the session's fast mode or Codex service tier, the user's Codex config defaults to the Fast tier (`service_tier = "priority"`), and the `fable` alias does not pin a version. So launch every reviewer with the explicit settings below, never as plain native sub-agents. If the harness reports a different model or a Fast tier for a run, count that reviewer as skipped. Do not search session logs or transcripts to confirm models.

### In T3 Code

- Use `delegate_task` with `role: "review"` and a `target` naming `model`, `providerInstanceId`, and `options`.
- Astra: `gpt-6.3-astra` with `{reasoningEffort: "xhigh", serviceTier: "default"}`.
- Fable: `claude-fable-5-2` with `{effort: "xhigh", ultracode: false}`.
- Neon: `gemini-4-neon` with `{thought_level: "xhigh"}`.
- Add `fastMode: false` wherever `orchestrator_capabilities` lists that option.
- Instances: the reviewer on this thread's provider uses this thread's instance. Each other reviewer uses the same client account's instance; if none clearly matches, the provider's default instance (the one named after the driver, such as `codex` or `antigravity`). Launch with these pinned IDs even if the capabilities list omits the model. Only if a launch fails, call `orchestrator_capabilities` with `search` set to that model ID and retry once on an instance that lists it. Name the instances in the report.
- To stop a late reviewer, use `task_cancel`.

### Elsewhere

- Use an awaited `agent-orchestrator` run with `--out-dir` inside `pre-pr-review`'s temp directory, so nothing lands in the repo.
- Astra: `--engine codex --model gpt-6.3-astra --reasoning xhigh --service-tier default`. Pin the standard tier explicitly even when the helper does not recognize this version of Astra.
- Fable: prefix the command with `CLAUDE_CODE_DISABLE_FAST_MODE=1 CLAUDE_CODE_NO_MODEL_FALLBACK=1` and pass `--engine claude --model claude-fable-5-2 --reasoning xhigh`.
- Neon: `--engine antigravity --model gemini-4-neon --reasoning xhigh`.
- In Claude Code, run each as a background command with a timeout above the helper's 45-minute ceiling. In Codex, start them in one foreground shell call with `&`, then `wait`, under a timeout above that ceiling, and read each run's manifest for its exit code.
- This review is the explicit request that lets these runs go past `agent-orchestrator`'s two-pass limit and run in the background.
