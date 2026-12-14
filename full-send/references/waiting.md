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
