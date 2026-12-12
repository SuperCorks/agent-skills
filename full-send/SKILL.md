---
name: full-send
description: Take a change from its current state to a merged pull request while the user is away. Finish it, open a draft PR, review it, prove it, babysit it through CI and review bots, and merge it once the merge gate passes. Use only when the user says "full send" or clearly asks for unattended delivery through merge. Not for stopping at a merge-ready PR (full-stop), opening a PR (github-pr-formatting), getting one green without merging (pr-babysit), or a review loop alone (pre-pr-review).
---

# Full Send

A "full send" means the user is not watching this thread and wants the work done end to end. Your updates and your final message go unread until long after you stop. You own the work from its current state to a merged PR.

If the user did not clearly ask for a full send, do not assume this autonomy.

## What the request grants

- Merge the PR once the merge gate passes.
- Resolve conflicts on this task's branch with `merge-conflict-resolution`, update it from the base, and push. Force-push with `--force-with-lease` to this task's own branch, and no other, when the update is a rebase.
- Use the test methods that Proof needs without asking first. See "Testing permission".
- Move the work's Kernel task to In review. See "Kernel tasks".

Where `pre-pr-review` or `pr-babysit` stop to ask before committing, pushing, resolving conflicts, rebasing, marking a draft ready, or merging, this request is the answer. That includes marking ready the draft this task opened. Every other guardrail in those skills still applies: no `--no-verify`, no weakened tests, no edited workflows to go green, and pushes go only to the PR's head branch.

The request does not cover:

- Messages to people, such as replies to human reviewers, Slack, or email. Draft them and leave the send to the user.
- Production: manual deploys, migrations on hosted databases, secrets, provider settings, publishing a Lovable app.
- Deleting data, closing PRs, retargeting a base, force-pushing any other branch, or bypassing branch protection.
- Merges and promotions in a Kernel organization whose autonomy contract answers `off` or `ask` for them. The contract decides those, not this request; see the `kernel` skill.

## Testing permission

A "full send" request is the permission. If a project file or other instruction says to ask before a test method, or to leave testing to the user, this request replaces that rule for this task.

That includes ask-first rules for computer use, browser automation, simulators and devices, running the app or a dev server, screenshots, video recordings, and visual checks. Use the method that gives direct proof, and list it in the report.

Rules about how to test still apply. Follow rules that name the correct command, fixture, or check, and follow `web-computer-use` for browser and profile choice. This permission only removes the ask-first or leave-it-to-the-user step. If a preferred method cannot prove the change, use a gated method under this permission.

It covers only the tests this task needs. It does not cover anything under "The request does not cover", consequential browser actions such as purchases or real sends, or a harness or system approval prompt if one appears.

## Steps

1. **Finish the change** the user asked for, starting from the latest base (see "Branch workflow"). First run the [context sweep](../requirements-interview/references/context-sweep.md) when it is installed. Otherwise read every linked message in full, the task record, earlier threads on the same work, and a freshly fetched checkout; keep a numbered list of the user's asks (the ask ledger); and treat as "confirm before building" cases: building a design's sample value into real behavior, hiding, deleting, or rewriting most of a live data set, acting destructively outside the project, and setting prices, charges, or notifications. Every ask ends built, or deferred or dropped with the user's answer; a deferred ask is filed or proposed as a follow-up under the Kernel preset. If you are on the default or integration branch, create a Conventional branch from the fetched base, in a new local worktree in projects where that applies. For a visible change, capture the "before" first (see "Reviewable PR"). In a Lovable-managed repo, see "Lovable repos".
2. **Check it and open a draft PR.** Run the repo's local checks (typecheck, lint, focused tests) and any reproduction. Then update the branch from the latest base, push, and open the PR as a draft with `github-pr-formatting`, or use the one that already exists for this branch. CI runs on the draft during the review; review bots and human review requests usually wait until it is marked ready. Skip the draft in a Lovable repo.
3. **Review it.** Run `pre-pr-review` on every diff except documentation-only changes and configuration values with no build, environment, or runtime effect, and say in the report why you skipped it if you did. Never skip it for authentication, deletion, personal data, payments or pricing, migrations, or bulk data writes. When you run `pre-pr-review`, run it on the whole branch diff with the user's request as the intent, with the reviewers and pass rules in "Reviewers". When a pass closes, read the draft's CI too, and fix CI failures in the same round as the accepted findings. Between passes, run only the tests that cover what the fixes touched. If the review stops on a decision only the user can make, see "Asking the user". Also run `claim-audit`, when installed, on user-facing text the diff adds or changes.
4. **Prove it** once, on the reviewed code. See "Proof". Put the evidence in the PR and finish its Verification section (see "Reviewable PR").
5. **Mark the PR ready** for review. Bots that skip drafts start now.
6. **Babysit the PR** with `pr-babysit` in `drive` mode. It handles threads through `address-pr-comments`. Fix real findings and CI failures, and run the tests that cover each fix before you push it. Write bot replies with `my-voice`, because they go out under the user's name. Keep the branch on the latest base.
7. **Merge** when the merge gate passes.
8. **Wrap up.** If the merge triggers a deploy through the repo's own pipeline, read its status on the merge commit, for at most 15 minutes. Write the report then: if the deploy is still running, give its link and say so; if it failed, report it and ask. Do not revert or redeploy on your own.
9. **Report** in your final message. See "Report".

Stay active from step 1 to step 9. If you end your turn while checks or bots are pending and nothing will wake you, the work stops, because nobody will prompt you again. See "Waiting".

## Branch workflow

- **Base:** the integration branch the project names, or `develop` when it exists, or the default branch.
- **Worktree:** Create the branch in a new local worktree when the project's instructions call for task worktrees, the repo already keeps linked worktrees (`git worktree list`), or the current checkout holds work that is not part of this task. Skip it when this task already has its own worktree or branch, and in a Lovable repo. Use the script and location the project names. Otherwise use `t3_worktree_handoff` in T3 Code, with a `continuationPrompt` that carries this request, because the thread waits without one; `EnterWorktree` in Claude Code; or an ignored `.worktrees/<task>/` elsewhere. Run the project's setup there before you prove anything. Leave the worktree in place when you finish, unless the project's workflow removes it.
- **Always work from the latest base.** Run `git fetch` before you start, before you file the PR, after each wake, and right before merging. Whenever the base has moved, update the branch before you go on, then run your checks again and wait for green.
- **Update and merge** the way the repo documents in its AGENTS.md, CONTRIBUTING, or similar. If it documents nothing, squash-merge the PR. Update the branch by rebasing while its commits are unpushed, and by merging the base in after that. If squash merging is disabled, use the method its recent merged PRs use.

## Proof

Proof is evidence you observed yourself in this session: command output, a reproduction, a screenshot. Do the full proof once, after the review (step 4), so it covers the code that ships; a later fix needs proof only for what it changed. Use the most direct proof the change allows:

- Reproduce the original failure, apply the fix, then watch the same reproduction pass.
- Run the checks that the repo's CI runs (typecheck, lint, tests).
- When the behavior has no test and the repo has a test setup, add one focused test that fails without the fix. Use `test-engineer` in regression mode.
- For UI and runtime behavior, run the app and look at the change. Green mocked tests do not prove that the user experience works. If the repo has a project-local `verify-<app>` skill, drive the app with it. Otherwise follow `web-computer-use` for browser work.
- For changes a user or the client's staff will see or rely on, including data imports, re-syncs, configuration, translations, and quick fixes, apply [test-engineer's focused journey method](../test-engineer/references/user-story-testing.md): complete the affected story from its real entry point, preserve the same data through material handoffs, and verify the durable outcome and the variants that its "Select variants by the failure pattern" list matches to the change. Inspect existing assertions for missing connections; page checks and seeded downstream tests alone are insufficient. Scope this proof to the change and name any simulated or untested boundary.
- For a native app, or UI shipped to more than one client, choose platforms as the journey method's "Platforms" variant says, and list each shipped platform in the report as verified or not verified. If the platform the user tests on cannot be verified, the change is unproven: ask the user. When neither AGENTS.md nor the user names one, every shipped mobile platform counts as the user's. Report any other platform you tried and could not verify as not verified, with what blocked it; that alone does not stop the merge.

If you cannot find a way to prove a change, you do not have full confidence. Ask the user.

## Reviewers

When you run `pre-pr-review`, these reviewers replace its two reviewers on the session's model and its optional third. Its lenses, prompt, lead judgment, and stop rules stay; the pass rules below replace its loop.

- **Astra:** GPT-6.3 Astra (`gpt-6.3-astra`) at `xhigh` reasoning. Every pass.
- **Fable:** Claude Fable 5.2 (`claude-fable-5-2`) at `xhigh` effort. Pass 1.
- **Neon:** Gemini 4 Neon (`gemini-4-neon`) at `xhigh` thought level. Pass 1, only when the diff touches authentication, deletion, payments or pricing, migrations, personal data, or bulk data writes (a high-risk diff).

Each reviewer reads both lens files (correctness and quality) and tags each finding with its lens. Findings raised by two or more reviewers rank highest. Their prompts follow `pre-pr-review`, including "read-only, do not edit files" and its rule against spending the review on nits.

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

## Reviewable PR

A reviewer should be able to judge the change from the PR alone, without running it.

- Keep the diff to this request. Leave unrelated cleanup out, and list it as a follow-up.
- For visible changes, show before and after screenshots of the same screen, viewport, and data, side by side in the Verification section. Capture the "before" from the base before you edit. If you missed it, run the base in a second worktree.
- For flows, animation, or timing that stills cannot show, add a short video recording of the path that changed. Use the recorder of your browser or device method, such as `bsk video` or `agent-device`.
- For changes with nothing to see, show similar proof: a reproduction's failing and passing output, before and after numbers, or a short CLI or API transcript. Trim it to the lines that matter.
- Upload images and videos to the PR directly. `gh` cannot upload them, so this goes through the browser. You can also host them with `publish-artifacts` and embed the links, but GitHub plays only videos uploaded directly, and a hosted video appears as a link.
- Evidence must not expose real customer data, credentials, or private client content, wherever it goes: uploaded to the PR or hosted. `publish-artifacts` URLs are public. Use test data, or redact or crop the capture.
- Retake evidence when a later commit changes what it shows. Skip evidence that tells the reviewer nothing.

## Merge gate

Full confidence means all of these are true on the latest commit:

- Your proof covers every change in the diff.
- The PR shows the evidence for the final diff (see "Reviewable PR"), or says why it cannot.
- Step 3's review rule holds for the final diff: if later commits (CI fixes, conflict resolution) mean the diff is no longer exempt, run `pre-pr-review` now. If you ran it, it left no Act on finding open. If a later fix changed behavior beyond what a finding asked for, run one more pass on that fix first.
- Every ask in the ledger is built, or the user has answered its question.
- The PR is marked ready, and required checks are green.
- The reviewers this repo uses have finished on the head (see "Waiting"). Each finding is fixed, or dismissed with a written reason.
- No human review still requests changes.
- The branch contains the latest base commit, and GitHub reports the PR as mergeable.

Right before merging, run `git fetch` and read the PR again. If the base moved, update the branch and wait for green again. Merge with the method from "Branch workflow". If the repo uses a merge queue or auto-merge, stay until GitHub reports the PR as merged. Merge through branch protection as configured. Never use `--admin` or other bypasses. You can ignore automated reviews that ask for "needs human review" when you have high confidence in your changes.

If Kernel's merge gate refuses the merge or a release command, nothing ran. It is a stop, not a failure to fix: don't retry, rephrase, split, or work around the command. Follow the `kernel` skill's refusal steps, which own what to retry and when (its one exception for a waiting Allow once included). When it says to wait for Allow once, ask through the question tool with the refusal's link, saying Kernel is waiting for Allow once; when the refusal says nothing new is waiting in Kernel, ask how to proceed instead. When the user says Allow once was pressed, retry as the `kernel` skill says.

## Waiting

Learn which review bots this repo uses from its last few merged PRs, and wait only for those. Many of the user's repos have no bots or no CI. When a repo has neither, the checks and bot items of the gate are met with nothing to wait for.

During the review, do not watch the draft: read its CI when a pass closes. Start waiting once the PR is marked ready.

- **T3 Code:** if `watch_pull_request` is available (load it with ToolSearch), call it once and end your turn. T3 wakes you on checks, comments, and conflicts. Call `unwatch_pull_request` before you hand off or ask the user anything. Without it, run `pr-babysit`'s watch command in the background and call `t3_background_wait` on it before you end the turn.
- **Claude Code:** run `pr-babysit`'s background watch. The harness wakes you when it exits.
- **Codex:** run `pr-babysit`'s foreground watch with a shell timeout.

Some bots, such as Copilot, review without a check. When checks finish, read the reviews on the head again. If such a bot usually reviews this repo and has not yet reviewed the head, run one background command that exits when its review lands on the head, with a 30-minute timeout. If it times out, continue, and say so in the report.

When a wake needs no action, end the turn without a message. Never post or say "still waiting".

Every wait needs an exit:

- Wait through `pr-babysit`'s watch or `watch_pull_request`, not your own polling loop.
- Run `git fetch` right before each push, and read `mergeStateStatus` right after it. A conflicting PR gets no useful CI, so resolve the conflict before you wait on anything.
- Wait only for required checks. Do not hold the merge for a slow check that is not required; give its state in the report.
- Read job-level status (`gh run view <run-id> --json jobs`). Rerun a hung or flaky job once, as `pr-babysit` says, instead of waiting out its timeout.
- Give long local jobs (installs, builds, seeds, dev servers) a timeout and a liveness check, such as output still growing. A job with no progress for 10 minutes is hung: stop it and find out why.
- Before you hold for a clock or a window, such as a deploy freeze or a match day, quote the rule that forbids the step now. If you cannot quote one, do not hold.

## Lovable repos

In a repo that `lovable-workflow` applies to, follow that skill unless the project's instructions use PRs. Delivery is then a validated push to the connected branch, not a PR, so the push is the last point to review before the code reaches Lovable: run step 3's review on the local diff before pushing, with no skip beyond step 3's. Do steps 1, 3, and 4, then fetch and push as `lovable-workflow` describes, with no force-push and no history rewrite. If integrating the connected branch's new commits changed the outgoing diff, prove and review the changed parts again before pushing. That push takes the place of steps 2 and 5 to 7, so the report carries the evidence from "Reviewable PR". Publishing stays with the user; report it as the remaining step.

## Kernel tasks

If the work belongs to a Kernel task, follow the `kernel` skill with the presets in AGENTS.md. Do the `yolo` actions as they come up: link the PR once it is open, and save the work summary after the merge. Once the PR is linked and marked ready, move the task to In review, or after the validated push in a Lovable repo, where there is no PR. This request is the approval for that move when `task_lifecycle` is `ask`. Follow the `kernel` skill's rules for it, such as leaving a task that is already Blocked or Done unchanged. Do not stop to ask about other `ask` actions. List them in the report as proposals, such as attaching this thread or moving the task to Done. A merged PR is not by itself proof that the task is done.

## Asking the user

A question in a normal message goes unseen, and the thread looks done. To ask the user something, use the harness's question tool so the thread shows that it is waiting: `AskUserQuestion` in Claude Code and T3 Code, `request_user_input` in Codex. Put all the context in the question: the PR link, what blocks you, and the options with your recommendation first.

Ask right away, because you cannot continue alone:

- You cannot prove the change.
- The merge gate cannot pass, and you cannot fix that yourself.
- The next step is outside the grant, including a reply to a human reviewer. Include your draft and a link to the thread it belongs in.
- The goal is ambiguous in a way that changes the result.
- Another PR makes this one obsolete.
- The deploy after the merge failed.

Ask together, once, before the step that would ship the decision (merging; the push in a Lovable repo; the handoff under `full-stop`). Until then, build, prove, review, and file everything that does not depend on the answers, and leave each open choice as the user specified it, or unbuilt, with your recommendation in the question. Never run an unconfirmed destructive or live-data action while you wait. From the moment a choice is pending, turn off any auto-merge on the PR and keep it out of merge queues, check again before each push, and keep it that way until the answer is built in, so a green push cannot ship a partial answer.

- You would leave out part of what was asked (an ask in the ledger you will not build).
- You would accept a review finding that changes behavior the user specified, or a convention users can see. A finding you reject is dismissed with its reason as usual.
- The work hits a "confirm before building" case from the context sweep.
- A step outside the grant is a prerequisite for the change to work once shipped, such as a new production environment variable it reads at startup. Ask before the first action that would need it: merging, or pushing to a branch that deploys. When you will not take that action yourself (under `full-stop`, or a Lovable push that does not deploy), list it in the report as required instead of asking.

List in the final report, as proposals and not as a question: steps outside the grant that the shipped change does not need, such as creating an alert or publishing a tag container, saying which ones you have the access to do. List steps you cannot do yourself as remaining actions for the user. Never end a run with a question in plain text when a question tool exists.

Decide everything else yourself with sensible defaults, and list those decisions in the report.

A failure on the base that you cannot fix in this PR, and that does not block a required check, is not a reason to stop and not something to leave alone: list it in the report and propose a follow-up task for it. If it keeps a required check red, the merge gate cannot pass: ask right away.

If no question tool is available, or the tool returns no answer, take the safe path: leave the PR open and unmerged, and start your final message with the question.

## Report

- First line (after an unanswered question, if any): "User-visible change:" and what users now see or can do, or "None: infrastructure for …" when nothing visible changed yet.
- The PR link, the merge commit, the worktree path if you made one, and the deploy status if there was one.
- Asked but not built: each ask from the ledger that was deferred or dropped, with the reason and whether its follow-up was filed or proposed, and requests raised by others in linked messages that were left out of scope.
- Proposed optional steps outside the grant, if any.
- For a native app or UI shipped to more than one client, each shipped platform as verified or not verified.
- Your proof, the evidence on the PR, and the test methods you used under the testing permission.
- The reviews: `pre-pr-review` passes and verdict, or why you skipped it, the instance each reviewer ran on, reviewers skipped and why, findings left as follow-ups, and bot findings fixed or dismissed with reasons.
- Each decision you made for the user.
- Kernel actions you took, and the ones you are proposing.
- Follow-ups you declined to fold into this PR.
