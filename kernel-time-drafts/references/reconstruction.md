## Reconstruct work when needed

Start with Kernel's portfolio, tasks, recorded time, and open drafts. Reuse existing tasks by UUID and preserve billing settings. Search before proposing tasks; proposed tasks stay inside the draft until acceptance.

Use relevant available evidence: dated agent conversations, task work notes, authored Slack or email, meetings, and version history. Follow the relevant reader skills. Reading history does not authorize messages or changes in those sources.

- Exclude work already covered on the same task: add no block when a recorded entry, another open draft, or another block in this draft already spans that task's work around the same time. Never alter recorded time.
- Agent execution is not a human timesheet. Outside an [agent time policy](agent-time.md), do not charge an entire background run, overnight wait, deployment queue, or thread lifespan. Deduplicate inherited messages and child-agent work against the parent assignment.
- Messages and commits establish work, rarely its precise duration. Label reconstructed durations and placement as estimates in the entry's **draft note**, never its work note (see [Work note and draft note](../SKILL.md#work-note-and-draft-note)). Retain useful source links, and leave uncertain client attribution unresolved.
- Do not manufacture work for a client merely because it exists in the portfolio. Mention meaningful coverage gaps.

### Attention evidence from T3 and Kernel

Read both attention logs before estimating durations. Keep every output private, like other
source history.

1. **T3:** [scripts/t3_attention.py](../scripts/t3_attention.py) opens an environment's
   `userdata/statev2.sqlite` read-only and prints, per thread, the user's views, read aloud
   listens, messages, approvals and other touches in the window. Run it for every environment
   with threads in the window: a remote environment keeps its own database, so run it there
   read-only.

   ```bash
   python3 scripts/t3_attention.py --db ~/.t3-fork/userdata/statev2.sqlite \
     --start 2026-11-05T00:00:00-05:00 --end 2026-11-06T00:00:00-05:00 \
     --read-aloud-dir ~/.t3-fork/userdata/read-aloud > /private/path/t3-local.json
   ```

2. **Kernel:** [scripts/kernel_attention.py](../scripts/kernel_attention.py) reads Kernel's
   attention ledger for the same window (`GET /attention/observations` and the weeks' coverage,
   owner-only, `attention:read`) and combines it with every T3 output you pass. It reads
   `KERNEL_AGENT_API_KEY`, so run it through `zsh -lic` when the key isn't in the environment.

   ```bash
   python3 scripts/kernel_attention.py \
     --start 2026-11-05T00:00:00-05:00 --end 2026-11-06T00:00:00-05:00 \
     --t3 /private/path/t3-local.json --t3 /private/path/t3-remote.json > /private/path/attention.json
   ```

Estimate from the combined output. Its `threads` keep each T3 thread's messages, touches,
switches and first plays, and replace `attended` with the union of both logs, so time seen by
both counts once:

- `t3Minutes` and `kernelMinutes` give each log's own total. `kernelOnly` lists the attended time
  only Kernel saw, for example from an environment whose database you could not read. A thread
  with `t3Minutes: null` came only from Kernel: it has no messages or touches, so find its title
  and messages through the thread reader before using it.
- `kernelUncountedListenMinutes` is autoplay with no sign of the user nearby. It is not attended
  time.
- `outsideT3` holds the ledger's other lanes, each with its organization, project or task hint:
  - `meeting`: calendar meetings. `measured: false` means the scheduled length, not the actual
    one. Check recorded time first: a meeting is often already tracked.
  - `kernel_ui`: time on Kernel pages, by `area`. Planning in Kernel is rarely client work: count
    it only when the area or entity ties it to a client task.
  - `send_estimate`: estimated composing time for sent Slack or email messages
    (`measured: false`). Treat it like the composing allowance around T3 messages, and don't add
    it again for messages already counted that way.
  - `foreground`: the app in front, such as a browser, with any hint. Use it for work outside T3,
    such as browser work during a handoff.
- `coverage` lists, per local day, the lanes that had time and the standing gaps that apply, such
  as CLI turns or phone reading that is never collected. Missing time in an uncovered lane is a
  gap to report, not evidence of no work.

For T3 threads:

- `attended` is the strongest evidence of the user's own time on a thread. It merges two kinds of
  entry from the attention logs:
  - Views: the thread on screen in the app in front while the user used it.
  - Listens: read aloud that the user started, or that autoplay started with other signs of the
    user nearby.
- A desktop or web view that ends `idle` stops at the last input. Allow a few minutes of reading
  after it, never the whole gap.
- Base each task on its threads' attended time plus composing time around the user's messages,
  then apply the grouping minimum or the [agent time policy](agent-time.md). Agent run time between
  touches is not the user's attention.
- Listening to one thread while another is on screen is parallel work: count both.
- Messages, approvals, and listens show when the work happened. Place blocks at those times.
- `fallbackUntil` marks the part of the window before the environment kept an attention log.
  There, estimate from messages and touches as before, helped by:
  - `switches`: navigating to the thread.
  - `firstPlays`: the first play of a cached read aloud recording of one of its answers, matched
    by transcript. Replays and listening time are not recorded.
- `unmatchedFirstPlays` counts recordings tied to no thread, such as pronunciation previews.
- Put the basis in the draft note: attended minutes and which log they came from (T3, Kernel or
  both), plus any lane outside T3 that you used.
