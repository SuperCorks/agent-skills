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
- Move the work's Kernel task to In review. See [Kernel tasks](references/integrations.md#kernel-tasks).

Where `pre-pr-review` or `pr-babysit` stop to ask before committing, pushing, resolving conflicts, rebasing, marking a draft ready, or merging, this request is the answer. That includes marking ready the draft this task opened. Every other guardrail in those skills still applies: no `--no-verify`, no weakened tests, no edited workflows to go green, and pushes go only to the PR's head branch.

The request does not cover:

- Messages to people, such as replies to human reviewers, Slack, or email. Draft them and leave the send to the user.
- Production: manual deploys, migrations on hosted databases, secrets, provider settings, publishing a Lovable app.
- Deleting data, closing PRs, retargeting a base, force-pushing any other branch, or bypassing branch protection.
- Merges and promotions in a Kernel organization whose autonomy contract answers `off` or `ask` for them. Follow the `kernel` skill and ask in the thread for any required approval.

## Testing permission

A "full send" request is the permission. If a project file or other instruction says to ask before a test method, or to leave testing to the user, this request replaces that rule for this task.

That includes ask-first rules for computer use, browser automation, simulators and devices, running the app or a dev server, screenshots, video recordings, and visual checks. Use the method that gives direct proof, and list it in the report.

Rules about how to test still apply. Follow rules that name the correct command, fixture, or check, and follow `web-computer-use` for browser and profile choice. This permission only removes the ask-first or leave-it-to-the-user step. If a preferred method cannot prove the change, use a gated method under this permission.

It covers only the tests this task needs. It does not cover anything under "The request does not cover", consequential browser actions such as purchases or real sends, or a harness or system approval prompt if one appears.

## Steps

Read the linked guidance for each step before carrying it out. For a decision that needs the user, see [Asking the user](references/questions.md).

1. **Finish the change** the user asked for, starting from the latest base (see "Branch workflow"). First run the [context sweep](../requirements-interview/references/context-sweep.md) when it is installed. Otherwise read every linked message in full, the task record, earlier threads on the same work, and a freshly fetched checkout; keep a numbered list of the user's asks (the ask ledger); and treat as "confirm before building" cases: building a design's sample value into real behavior, hiding, deleting, or rewriting most of a live data set, acting destructively outside the project, and setting prices, charges, or notifications. Every ask ends built, or deferred or dropped with the user's answer; a deferred ask is filed or proposed as a follow-up under the Kernel preset. If you are on the default or integration branch, create a Conventional branch from the fetched base, in a new local worktree in projects where that applies. For a visible change, capture the "before" first (see [Reviewable PR](references/evidence.md)). In a Lovable-managed repo, see [Lovable repos](references/integrations.md#lovable-repos).
2. **Check it and open a draft PR.** Run the repo's local checks (typecheck, lint, focused tests) and any reproduction. Then update the branch from the latest base, push, and open the PR as a draft with `github-pr-formatting`, or use the one that already exists for this branch. CI runs on the draft during the review; review bots and human review requests usually wait until it is marked ready. Skip the draft in a Lovable repo.
3. **Review it.** Run `pre-pr-review` on every diff except documentation-only changes and configuration values with no build, environment, or runtime effect, and say in the report why you skipped it if you did. Never skip it for authentication, deletion, personal data, payments or pricing, migrations, or bulk data writes. Use the user's request as the intent for the whole branch diff. [Divide the workflows](../pre-pr-review/SKILL.md#divide-the-workflows) before launch, using the models and pass rules in [Reviewers](references/reviewers.md). When a pass closes, read the draft's CI too, and fix CI failures in the same round as the accepted findings. Between passes, run only the tests that cover what the fixes touched. If the review stops on a decision only the user can make, see [Asking the user](references/questions.md). Also run `claim-audit`, when installed, on user-facing text the diff adds or changes.
4. **Prove it** once, on the reviewed code. See "Proof". Put the evidence in the PR and finish its Verification section (see [Reviewable PR](references/evidence.md)).
5. **Mark the PR ready** for review. Bots that skip drafts start now.
6. **Babysit the PR** with `pr-babysit` in `drive` mode. It handles threads through `address-pr-comments`. Fix real findings and CI failures, and run the tests that cover each fix before you push it. Write bot replies with `my-voice`, because they go out under the user's name. Keep the branch on the latest base.
7. **Merge** when the merge gate passes.
8. **Wrap up.** If the merge triggers a deploy through the repo's own pipeline, read its status on the merge commit, for at most 15 minutes. Write the report then: if the deploy is still running, give its link and say so; if it failed, report it and ask. Do not revert or redeploy on your own.
9. **Report** in your final message. See [Report](references/report.md).

Stay active from step 1 to step 9. If you end your turn while checks or bots are pending and nothing will wake you, the work stops, because nobody will prompt you again. See [Waiting](#waiting).

## Branch workflow

- **Base:** the integration branch the project names, or `develop` when it exists, or the default branch.
- **Worktree:** Create the branch in a new local worktree when the project's instructions call for task worktrees, the repo already keeps linked worktrees (`git worktree list`), or the current checkout holds work that is not part of this task. Skip it when this task already has its own worktree or branch, and in a Lovable repo. Use the script and location the project names. Otherwise use `t3_worktree_handoff` in T3 Code, with a `continuationPrompt` that carries this request, because the thread waits without one; `EnterWorktree` in Claude Code; or an ignored `.worktrees/<task>/` elsewhere. Run the project's setup there before you prove anything. Leave the worktree in place when you finish, unless the project's workflow removes it.
- **Always work from the latest base.** Run `git fetch` before you start, before you file the PR, after each wake, and right before merging. Whenever the base has moved, update the branch before you go on, then run your checks again and wait for green.
- **Update and merge** the way the repo documents in its AGENTS.md, CONTRIBUTING, or similar. If it documents nothing, squash-merge the PR. Update the branch by rebasing while its commits are unpushed, and by merging the base in after that. If squash merging is disabled, use the method its recent merged PRs use.

## Proof

Proof is evidence you observed yourself in this session: command output, a reproduction, a screenshot. Do the full proof once, after the review (step 4), so it covers the code that ships; a later fix needs proof only for what it changed. Use the most direct proof the change allows:

- Reproduce the original failure, apply the fix, then watch the same reproduction pass.
- Run the checks that the repo's CI runs (typecheck, lint, tests).
- For changed database operations, including backend-only changes, [verify permissions as the application's runtime role](../test-engineer/SKILL.md#database-permissions).
- Carry the [selected regression and separate blocker proofs](../test-engineer/SKILL.md#review-findings) from review into final verification. When behavior lacks a test and the repo has a test setup, add a focused test that fails without the fix. Use `test-engineer` in regression mode.
- For UI and runtime behavior, run the app and look at the change. Green mocked tests do not prove that the user experience works. If the repo has a project-local `verify-<app>` skill, drive the app with it. Otherwise follow `web-computer-use` for browser work.
- For changes a user or the client's staff will see or rely on, including data imports, re-syncs, configuration, translations, and quick fixes, apply [test-engineer's focused journey method](../test-engineer/references/user-story-testing.md): complete the affected story from its real entry point, preserve the same data through material handoffs, and verify the durable outcome and the variants that its "Select variants by the failure pattern" list matches to the change. Inspect existing assertions for missing connections; page checks and seeded downstream tests alone are insufficient. Scope this proof to the change and name any simulated or untested boundary.
- For a native app, or UI shipped to more than one client, choose platforms as the journey method's "Platforms" variant says, and list each shipped platform in the report as verified or not verified. If the platform the user tests on cannot be verified, the change is unproven: ask the user. When neither AGENTS.md nor the user names one, every shipped mobile platform counts as the user's. Report any other platform you tried and could not verify as not verified, with what blocked it; that alone does not stop the merge.

If you cannot find a way to prove a change, you do not have full confidence. Ask the user.

### Untested parts

Naming a gap in the report is not permission to ship it. List each part of this change that you simulated, did not run, or ran only on another device than the user's. A boundary counts when the change alters what crosses it or relies on an answer you have not seen from the real system; an unchanged service behind a mock does not. Try to test each part for real now. For what remains:

- **Ask before merging** when it touches money, sign-in, or data that could be lost or overwritten, or when it is the main change on the device the user uses. Say what nobody has seen work, what happens if it fails, and how to test it.
- **Otherwise** create a follow-up task that names the missing test, link it in the report, and continue, unless another rule here says to ask.

## Merge gate

Full confidence means all of these are true on the latest commit:

- Your proof covers every change in the diff, and each [untested part](#untested-parts) is now tested, accepted by the user, or filed as a follow-up task.
- The PR shows the evidence for the final diff (see [Reviewable PR](references/evidence.md)), or says why it cannot.
- Step 3's review rule holds for the final diff: if later commits (CI fixes, conflict resolution) mean the diff is no longer exempt, run `pre-pr-review` now. If you ran it, it left no Act on finding open. If a later fix changed behavior beyond what a finding asked for, run one more pass on that fix first.
- Every ask in the ledger is built, or the user has answered its question.
- The PR is marked ready, and required checks are green.
- The reviewers this repo uses have finished on the head (see [Waiting](#waiting)). Each finding is fixed, or dismissed with a written reason.
- No human review still requests changes.
- The branch contains the latest base commit, and GitHub reports the PR as mergeable.

Right before merging, run `git fetch` and read the PR again. If the base moved, update the branch and wait for green again. Merge with the method from "Branch workflow". If the repo uses a merge queue or auto-merge, stay until GitHub reports the PR as merged. Merge through branch protection as configured. Never use `--admin` or other bypasses. You can ignore automated reviews that ask for "needs human review" when you have high confidence in your changes.

Before a merge, staging or deploy push, or release, refresh the destination repository’s Kernel autonomy settings and use the Kernel skill to report covered actions. Ask for any required approval in the thread. Follow project instructions when no contract applies. Ordinary feature pushes need no report.

## Waiting

Learn which review bots this repo uses from its last few merged PRs, and wait only for those. Many of the user's repos have no bots or no CI. When a repo has neither, the checks and bot items of the gate are met with nothing to wait for.

During the review, do not watch the draft: read its CI when a pass closes. Start waiting once the PR is marked ready.

Follow the [watch instructions and time limits](references/waiting.md) for your harness.
