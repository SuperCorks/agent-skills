# Upstream source

This skill is adapted, not vendored. Edit it freely; there is nothing to refresh from upstream.

It was written from `skills/full-send/` in [t3dotgg/tstack](https://github.com/t3dotgg/tstack) at commit
`1085050f3baed1ac724caa4a8166145fb2ac88af` (2026-10-27):
<https://github.com/t3dotgg/tstack/tree/1085050f3baed1ac724caa4a8166145fb2ac88af/skills/full-send>

| Local file | Adapted from |
| --- | --- |
| `SKILL.md` and `references/*.md` | `skills/full-send/SKILL.md`. The waiting rules also draw on `skills/babysit-pr/SKILL.md`, and the PR-filing step on `skills/file-pr/SKILL.md`. |
| `agents/openai.yaml` | `skills/full-send/agents/openai.yaml`, with "review" added to the short description |

Upstream's skills were swapped for local ones:

| tstack | Here |
| --- | --- |
| `sol-loop` (a GPT Sol reviewer in a loop) | `pre-pr-review`, run on every diff except documentation-only and inert configuration changes, with GPT-6.3 Astra and Claude Fable 5.2 at `xhigh` in place of its session-model reviewers, plus Gemini 4 Neon for high-risk diffs (see the 2026-12-11 entry below) |
| `file-pr` | `github-pr-formatting` |
| `babysit-pr` and its `pr-wait` script | `pr-babysit` (threads through `address-pr-comments`), with T3's `watch_pull_request` when it is available |
| `leaving-pr-comments` | `github-pr-formatting` comment patterns and `my-voice` |

Local additions:

- What the grant does not cover: messages to people, production changes, and deletions.
- Overrides for the ask-first guardrails in `pre-pr-review` and `pr-babysit`. Their other guardrails stay.
- Proof through `test-engineer`, a project-local `verify-<app>` skill, and `web-computer-use`, with screenshots uploaded to the PR or hosted with `publish-artifacts`.
- Waiting only for the reviewers a repo uses, and one bounded wait for bots that review without a check.
- A branch workflow section: always work from the latest base, follow the update and merge workflow the repo documents, and squash-merge by default.
- When `pre-pr-review` runs, the merge gate requires it to leave no open findings.
- A context sweep and ask ledger before building, extra reasons to ask (scope cuts, review findings that override the spec, "confirm before building" cases), end-of-run offers for steps outside the grant, and report lines for the user-visible change, asks not built, and platforms verified.
- Lovable-managed repos deliver by pushing to the connected branch, and publishing stays with the user.
- Kernel presets: `yolo` actions run as they come up, and `ask` actions go into the report as proposals, except the In review move, which the request approves.
- Merge-triggered deploys get a status check, and a failed deploy is a question for the user.
- A new local worktree for the branch in projects where task worktrees apply.
- A "Reviewable PR" section: before and after screenshots, video recordings, and similar proof go in the PR, and the merge gate checks for them.
- A "Review pair" section (2026-11-10): `pre-pr-review` runs with Claude Fable 5.2 and GPT-6 Astra, both at `xhigh` and never in fast mode. Both launch with pinned settings rather than as plain native sub-agents: Astra runs use the standard Codex tier, which `agent-orchestrator` pins because the user's Codex config defaults to the Fast tier, and CLI Fable runs set `CLAUDE_CODE_DISABLE_FAST_MODE=1` and `CLAUDE_CODE_NO_MODEL_FALLBACK=1`. The lead confirms the model that answered.
- The Astra reviewer moved from GPT-6 Astra to GPT-6.2 Astra (`gpt-6.2-astra`) on 2026-11-18.
- Gemini 4 Neon (`gemini-4-neon` at `xhigh` thought level) joined Fable and Astra on 2026-11-20, turning the review pair into a review trio.
- Speed pass (2026-12-11), from a review of 91 full-send and full-stop runs (Nov 26 to Dec 11) where the review loop took a median 65 minutes, mostly idle, and long unbounded waits caused the worst overruns:
  - Reviewers: Astra and Fable by default, Neon only for high-risk diffs. A pass closes once Astra and one other report. Later passes review the fix delta with Astra plus the reviewers whose findings were fixed, and are skipped for copy, docs, tests, or dead code. Two passes, three for high-risk diffs.
  - A reviewer whose provider hits a usage limit or fails is skipped, with no wait or substitute. The log searches that confirmed each reviewer's model were dropped.
  - The PR opens as a draft before the review so CI overlaps it, and is marked ready after proof. Full proof runs once, after the review; tests between passes are targeted.
  - Waits have exit rules: fetch before pushes, read `mergeStateStatus` after, no holding for checks that are not required, rerun hung jobs, liveness checks on long local jobs, a quoted rule before holding for a clock, and a deploy watch of at most 15 minutes.
  - Optional steps outside the grant are listed as proposals, not asked as a closing question.
- On 2026-12-11, all review passes moved to GPT-6.3 Astra (`gpt-6.3-astra`) with the same `xhigh` reasoning and an explicit standard service tier in T3 and CLI runs.

The `full-stop` variant, which stops before the merge, is its own skill in `full-stop/`.

Left out on purpose: upstream's `pr-wait` script (its Greptile and Macroscope gating does not match these repos), the "smallest change that works" wording (the Ponytail ladder was declined on 2026-10-10), and the PR-body model attribution line (the harness adds its own).

## License

`tstack` is MIT licensed:

```text
MIT License

Copyright (c) 2026 Theo Browne

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
