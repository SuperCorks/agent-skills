---
name: full-stop
description: Take a change from its current state to a pull request that is ready for the user to merge, with nobody watching. Same workflow as full-send (finish, open a draft PR, review, prove, babysit), but never merge. Use when the user says "full stop", including a closing "Full stop." on a change request. Not for unattended delivery through merge (full-send) or for babysitting an existing PR on its own (pr-babysit).
---

# Full Stop

Do the same work as `full-send`, but stop with the PR ready for the user to merge. Never merge it.

Read [full-send](../full-send/SKILL.md) and follow it: its workflow, branch workflow and worktree rule, proof, reviewable PR, review with its reviewers and pass rules, babysitting, waiting, Kernel, and asking rules. A "full stop" request authorizes that work without a separate "full send" request. That includes full-send's testing permission: a "full stop" is the permission for the test methods Proof needs, even when a project file says to ask first. Its merge permission does not apply. The overrides below take precedence.

## No merging

You may commit, push, rebase, resolve conflicts, merge the base into the branch, and use `--force-with-lease` on this task's branch. Never merge the PR, enable auto-merge, add it to a merge queue, push to the default or integration branch, bypass branch protection, or have anyone else do these.

Turn off any auto-merge on the PR and take it out of any merge queue before work begins, and check again before each push. Report these changes. If you cannot prevent an automatic merge, report the blocker before going on.

In a Lovable-managed repo, pushing to the connected branch is the merge. Follow `lovable-workflow` up to that push, then stop with the validated change committed locally and report the commit as ready to push. With no PR to carry it, the handoff report holds the evidence from full-send's "Reviewable PR".

## Stop at the gate

Use full-send's merge gate as the readiness check. Replace its merge, wrap-up, and report steps with a handoff. Proof and review must cover the final diff: recheck behavior changes and meaningful conflict fixes before the handoff. The user decides from this PR, so its before and after screenshots, video recordings, and similar proof must match the final head.

Fetch the base and read the live PR: head, base, checks, reviews, and mergeability. Confirm it is open, marked ready (full-send's step 5), and not set to merge without the user. If someone else merged it, report that instead.

- **Ready to merge:** the merge gate passes. Leave the PR open and unmerged. If a prerequisite outside the grant must happen first (for example a production environment variable the change reads), say "ready to merge once" it is done and list it as required; do not stop to ask about it.
- **Waiting for required approval:** only a required human approval remains. Confirm that this is the actual blocker.
- **Blocked:** explain what prevents readiness, what you tried, and what is needed. Follow full-send's rules for asking the user.

In T3 Code, call `unwatch_pull_request` before the handoff or a question if you watched the PR. For a Kernel task, save the work summary at the handoff, since there is no merge to wait for. A "full stop" request is also the approval for full-send's In review move once the PR is linked. In a Lovable repo, where there is no PR, make that move at the handoff if the commit is ready to push.

## Handoff report

- First line: "User-visible change:" and what users will see or be able to do once merged, or "None: infrastructure for …".
- The PR link, the final head, the worktree path if you made one, and the verdict: ready to merge, waiting for approval, or blocked.
- Asked but not built: each ask from full-send's ledger that was deferred or dropped, with the reason and whether its follow-up was filed or proposed, and requests raised by others left out of scope.
- For a native app or UI shipped to more than one client, each shipped platform as verified or not verified.
- Prerequisites outside the grant that must happen before merging (for example a production environment variable the change reads), marked as required, and optional steps you could do, listed as proposals rather than a question.
- Whether the PR is still open and unmerged, and any auto-merge or merge-queue change you made.
- Your proof, the evidence on the PR, and the test methods you used under the testing permission.
- Include the `pre-pr-review` passes and verdict or the reason for skipping review. Name each reviewer's instance and path traced or requirement identified. Include the first regression and why it came first when applicable, gaps, skipped reviewers and reasons, follow-up findings, and bot findings fixed or dismissed with reasons.
- Each decision you made for the user, and the risks that remain.
- Kernel actions you took, and the ones you are proposing.
- Follow-ups you declined to fold into this PR.
