## Review packs

When you finish a task's work, submit its review pack before the work summary, including when the work was merged or shipped without waiting for review: the pack is the record of what was done and how to check it. A Track launch puts its pack in the Track proof's `reviewPack` instead, whatever `work_summaries` says (the Agent API guide's "Private sprint proof"). Otherwise the pack follows `work_summaries`, or the organization contract's answer: under `ask`, show the pack with the summary you propose; under `off`, skip it. Its screenshots and videos are task attachments under `task_attachments`; when that is `off`, use links and before/after text only.

Skip the pack only when the work is small or needs no review: a typo or copy fix, a dependency bump, a lookup or an answer with nothing to check. Say "No review pack: <reason>" in the work summary.

Write for someone who hasn't read the task, its comments or the code, and who reviews results, not file changes:

- `summary`: what was asked and what you did, in the product's terms.
- `items`, most important first: `look` says what to check and what they should see, with the result attached: a screenshot or video uploaded to this task (its exact attachment version), a permanent HTTPS `link`, or a `before` and `after` for the same input.
- `questions`: only decisions the user must make.
- `decisions`, `risks`, `followUps`: choices you made without asking, what is left or risky, new follow-ups.
- `pullRequests`, `commits` that no listed pull request contains, `tags` and `checks`. File and function names stay in the pull request.

Use synthetic or redacted content, never customer data or credentials. Read `GET /tasks/{taskId}/review-pack` for the current `version`, submit with `PUT` on the same path and an Idempotency-Key, and reread on `409`. A failed submission doesn't block anything else: say in the work summary and your reply that it failed, with its error code. When you address requested changes, or the result changes after a new commit, submit a new pack: reread `GET …/review-pack` and send the `version` it returns, never one you counted yourself. Requested changes reach you as a message in the thread; `state` is `changes_requested` until you resubmit.
