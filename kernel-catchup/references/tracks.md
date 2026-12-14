# Reviewing tracks

Use the [Kernel inventory](sources.md#kernel) and the [Agent API guide](https://app.krnl.work/api/agent-api.md#tracks).
Compare the current plan with the one that would exist after the proposed N, S, U and L items.
Keep the current snapshot for preflight and undo.

## Group work by outcome

- State each track's purpose in one line. Compare its members with **all** open client work
  and proposed tasks, including tasks that have no track. Look for missing steps, misplaced
  work, accidental duplicates and independent deliverables buried in one long list.
- Reuse a track when the tasks contribute to the same outcome. Split when the groups can ship
  independently and have distinct goals or handoffs. Consolidate overlapping work into an
  existing track when it serves the same purpose. Preserve intentional overlap such as a
  release track and a personal shortlist. Standalone work can stay outside tracks.
- Keep parallel branches together when they converge on the same deliverable. If a task bundles
  independently finishable outcomes with different blockers, show the scope split as U and N
  items first. Reuse existing tasks and cards, preserve completed work and leave estimates alone.
- Check every existing member's organization, including removals. A mixed or uncertain track
  is read-only in a single-client run. Report the client's part and the limitation without
  exposing other clients. Leave unrelated tracks, workspace column order and closed history
  alone. No bulk clearing, deleting tracks or launching work.

## Check the sequence

1. For each step ask what input it needs and who supplies it. Read an arrow as prerequisite
   → dependent. Use `build` when the output suffices and `deployment` only when it must be live.
   Record the required environment in the proposal and preserve it in task scope. A
   `deployment` edge alone cannot distinguish staging from production.
   Check for missing, reversed, duplicated or obsolete links, including waits that became
   unnecessary. A priority preference or shared project alone creates no dependency.
2. Combine local `edges` with task-level `inherited` requirements. One local deployment gate
   can strengthen an inherited build on the same pair. Removing that local edge leaves the
   inherited requirement intact. Changing task `dependencyIds` requires a direct user request
   under Kernel. Surface an incorrect inherited link separately. Never copy it into the local
   graph to fix it. Check `external[].waiting` and `verified` as counts only. Respect redaction.
3. Trace each branch through the join. Remove false chains and include every real prerequisite
   of a join. Preserve needed links when splitting tracks. A local edge cannot cross tracks.
   Keep a shared prerequisite in both when justified, or leave the split open if it would
   lose a required gate. Explain any reported `cycle` and propose a correction only when
   the evidence identifies the wrong edge.
4. Compare the ordered list with that sequence. Prefer prerequisites before dependents and
   preserve the owner's order among peers unless evidence calls for a change. Track rank
   breaks scheduling ties. List adjacency and canvas coordinates do not impose a wait.
5. Compare the validator's structural layers with live conditions. A task can start when its
   own requirements are met, even if another branch is still busy. Account for lifecycle,
   external waits, deployment proof and shared resources before naming work that can start
   together. A closed or merged PR alone proves neither deployment nor completion.

For example, NW-10 defines the schema. NW-11 builds the importer and NW-12 builds the preview
against that schema. Both can start after NW-10. NW-13 tests the preview against live imports,
so it needs NW-11 deployed and NW-12 built. Ordering the list 10, 11, 12, 13 creates no
reason to draw 11 → 12. If the importer is waiting for access, the preview can still proceed.

## Propose the difference

Use [one T item per changed track](changes-schema.md#track-edits). Show the membership and
order changes, edges added, removed or changed, the reason and the effect on parallel work.
Call out links lost by removing a member. For a move, add to the destination first and make
the source edit depend on it. If one side alone would misrepresent the work, re-show the
remaining plan after partial approval. Use [the apply procedure](apply-and-undo.md#track-writes)
to verify both the list and graph.
