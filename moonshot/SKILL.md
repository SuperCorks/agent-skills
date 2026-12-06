---
name: moonshot
description: Chase a deliberately unreasonable, measurable engineering target ("cut the payload 80%", "delete half the tests", "make relaunch 5x faster", "replace X with our own") by building the measurement first, iterating boldly and across models when one plateaus, then distilling the exploratory result into small mergeable PRs. Also writes such a prompt for another agent. Use when the user asks for a moonshot, a "delusional" or bold prompt, to boil the ocean, or for a big numeric improvement; not for routine fixes, single-bug diagnosis (bug-diagnosis), or splitting known work across workers (agent-conductor).
---

# Moonshot

Models learned from a world where big rewrites and drastic cuts rarely paid off, because a team had to build and maintain them. That prior is out of date. Given a goal it can check, an agent will work for hours or days, and enough "unreasonable" targets land that not trying is the bigger mistake. This skill sets that kind of target on purpose and makes it safe to chase. The ambition goes into the target. The measurement and the guardrails stay strict.

Pick the mode first:

- **Run:** chase the target in this thread (sections 1 to 5).
- **Write:** the user wants a prompt for another agent or thread. Write it from [Prompt ingredients](#prompt-ingredients) and stop.

## 1. Set the target

- Restate the complaint in the user's words and the exact scenario where it hurts (device, data, app state, network). The metric must measure that scenario. A model that measured cold launch when the complaint was reopening after sleep plateaued at 30% and called the goal impossible. A second model built a warm-resume bench and reached 83%.
- State the target as a number on that metric. Use the user's number. If they gave none, propose one that feels a little unreasonable: a 50 to 90% cut, 2 to 10x faster, half the code. Never lower it before trying. Only measurements can lower a target.
- Run a lucidity check before starting. In a few lines, say how insane the target is: what would have to be true, what it could break, and the real trade-offs (user-visible behavior, correctness, public API, security, data). Cut scope only for a trade-off you can name. "This is a big change" or "the architecture makes this hard" doesn't count. Ask the user only about trade-offs that are theirs to make, such as dropping a feature.
- Write the guardrails down as fixed: what users see, correctness checks, security, and data integrity. The target can be wild. The guardrails don't move.
- For a first moonshot in a repo, prefer a low-blast-radius target (tests, build or CI time, internal tooling, payload size behind a bench). If it goes well, lean in. If it causes problems, revert and adjust.

## 2. Build the measurement first

An agent can push indefinitely only against something it can check. Do this before changing any code.

- Build a bench or eval that reproduces the complaint through the real entry point with real-shaped data: a sanitized copy of the user's real database or threads, the real device or simulator, production-sized inputs. Toy inputs make the result look better than it is.
- Record a baseline for each case. Measure timings the way `bug-diagnosis` does (at least five alternating runs, median with range, a named limiter).
- Add a correctness gate: the existing tests and type checks, plus behavior checks on whatever is being cut. For deletion targets (tests, code, dependencies), define the signal that must survive. For example, keep every test that has caught a real regression or covers what types can't.
- Confirm you can verify end to end: run the app, click through it, use the real data. If you can't, fix that first (`project-verification-bootstrap`, when installed) or tell the user exactly what's missing. Without verification, a moonshot is just a big diff.
- For targets with no natural number (design quality, copy, UX), write a rubric and have independent judges score it: other models or fresh sub-agents with nothing to defend. Set a bar, such as every judge giving 9/10 or higher on every criterion.

## 3. Explore boldly

- Work in a branch or worktree, never the shared checkout. Everything here is exploratory until section 5.
- Treat the existing code as a suggestion. If you don't like it, throw it away and start over. Replacing a library, a tool, or a foundational layer (your own worktree cloning instead of git, your own wire format) is allowed when the measurement says it pays.
- List the candidate approaches before coding, including at least one that seems unreasonable, and rank them by expected gain on the bench.
- For wide sweeps, such as classifying thousands of tests or scanning every payload field, fan out cheap sub-agents with a shared rubric and decide on their findings yourself.
- Loop: change, measure, keep or revert, log. Keep a progress log of each iteration, what changed, and the numbers for every case. When progress plateaus, ask whether the bench still measures the complaint, profile for the real limiter, and try an approach that is structurally different from the last one.
- When one model taps out, hand the target, the bench, the guardrails, and the log to a different model. Models find different openings. Use `agent-orchestrator` for a cross-harness worker and `candidate-bakeoff` for parallel attempts. For multi-hour or multi-day runs, conduct the work with `agent-conductor` or the harness's long-running goal mode.
- Don't come back for permission mid-run except for a decision that belongs to the user.

## 4. Stop

Stop when the target is met on every case (or on the share agreed in section 1), or when you can show a measured limit. A measured limit needs evidence: a profile showing the floor (the remaining time is network round trips, the remaining bytes are the user's actual content), at least two structurally different approaches tried, and, when another model is available, one fresh attempt by it. "Seems unrealistic" is not a limit.

## 5. Ship by distilling

- The exploration branch is proof that the win exists. It isn't necessarily the PR. If its diff is too big to review well, keep it as a reference and extract the biggest wins into small PRs: one win per PR, each with before-and-after numbers from the same bench, ordered by gain per line changed. A 36,000-line exploration once became a 300-line PR that kept most of the win.
- Keep the bench or eval in the repo as regression coverage so the win can't quietly erode.
- Deliver through `full-stop`, `full-send`, or `github-pr-formatting`, whichever the user asked for. Commit only if asked.

## Report

- Target, metric, scenario, and guardrails
- Baseline to result for each case, plus the total
- What moved the number and what didn't
- Models used and where each one plateaued
- Stop reason: target met, or the measured limit and its evidence
- Distillation: PRs opened or planned with their numbers, and where the exploration branch lives

## Prompt ingredients

A moonshot prompt for another agent includes:

1. The complaint in plain words and the real scenario it happens in.
2. A bold numeric target ("by about 80%", "no more than 300 KB to open a thread").
3. How to measure it, or an instruction to build the bench first from real data.
4. Permission language: "be bold", "don't be scared of boiling the ocean", "if you don't like the existing code, throw it away and start your own".
5. The fixed guardrails.
6. An iterate-until clause: "iterate until you get there; don't come back until the target is met or you can show with measurements why it can't be".
7. Independent review of risky cuts by other models or reviewers, when relevant.
8. How to deliver (a PR through `full-stop`, a report, an exploration branch).

Example:

> Opening a thread on my phone over a bad connection takes forever, because we send megabytes before the last reply even shows. Cut what the app and thread views load by about 80%; nothing should need more than 300 KB to show what's going on. First build a bench from a sanitized copy of my real database that measures bytes over the wire for new threads, long threads, and threads with many child threads, and record the baseline. Be bold: if the current loading model is the problem, replace it. What a user sees after loading must not change, and all tests must pass. Have a second model review each cut. Iterate until you hit the target or can show with measurements why it's impossible, then open the PR. Full stop.
