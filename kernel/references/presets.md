# Management presets

Resolve each setting independently under the [autonomy contract](autonomy.md).
Without a contract, use the most specific applicable project, workspace or host-global
`AGENTS.md` that supplies that setting under `kernel:`. Missing settings default to `ask`.

- `off` skips the action and any offer. A direct request overrides the preset for that action.
- `ask` requires approval for the proposed action and target before writing.
- `yolo` authorizes only that action when its conditions are met. It grants no extra API access.
  Report feedback still requires approval because replies reach readers outside the workspace.

| Setting | Scope and what to show for approval |
| --- | --- |
| `thread_attachment` | Current thread and each task being worked on. |
| `task_lifecycle` | Proposed completion, move to Blocked or return from Blocked. |
| `in_review` | Proposed In review move after opening or linking the task's pull request. |
| `work_summaries` | Work notes at completion and meaningful pauses, and the task's review pack when its work is finished: exact Markdown or pack and destination task. Under `off`, skip preparation too. |
| `github_prs` | Pull request URL and destination task. |
| `task_attachments` | Each file name or link and destination task. |
| `task_metadata` | Exact title, description or tag changes and target task. |
| `follow_up_tasks` | Each proposed title, notes and destination. List created tasks in your reply. |
| `portfolio_pages` | Exact change, project or organization, page and tab. List changes in your reply. |
| `report_feedback` | Each thread and exact reply or resolution. Even with `yolo`, get approval before posting or resolving. |

## Scope limits

- Thread attachment covers user-identified work targets and tasks discovered within the
  authorized assignment. It never expands the assignment.
- Lifecycle automation covers only three moves, described in
  [Task completion and other lifecycle changes](lifecycle.md#task-completion-and-other-lifecycle-changes):
  `task_lifecycle` covers Done/completed and the Blocked move and its return, and `in_review`
  covers only the In review move after you open or link the task's pull request. Neither
  authorizes the other's moves. Every other transition, including Dropped and reopening, requires
  a direct user request under every preset; do not initiate or offer those transitions, except as
  the [catch-up exception](lifecycle.md#catch-up-exception) allows.
  Completing a smaller assignment or stopping a Codex or T3 Code turn does not complete the whole
  Kernel task.
- When summaries are enabled, prepare one at completion and at meaningful pauses after substantive
  work: a blocker, stop, or handoff. Routine questions, polling, or pauses with no new work do not
  produce summaries. Describe completed work, evidence, and any remaining work or blocker; do not
  imply completion merely because you are pausing. Do not save the same summary again on resume.
- Pull request automation covers only linking a pull request you opened or pushed for the current
  Kernel task. Unlinking, or linking a pull request you did not author in this work, requires a
  direct user request under every preset.
- Keep approvals independent. Approving thread attachment grants no other action and vice versa.
  Dates, priority, Duration and time records fall outside `task_metadata`.
- Summary `off` does not suppress ordinary conversation answers or a directly requested summary.
  Do not query association or work-note endpoints solely to offer management that is off.
