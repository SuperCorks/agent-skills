## Inbox analysis diagnosis

When the user asks why an email or Slack message did not become a suggestion:

1. Call `GET /inbox-sources` to resolve the intended account or workspace.
2. Call `GET /inbox-analysis-history` with the narrowest available combination of `sourceId`, `provider`, `threadId`, `providerRecordId`, `from`, and `to`. Follow `nextCursor` when necessary.
3. Inspect `status`, `decision.classification`, `decision.planningFit`, `decision.summary`, `decision.suggestionOperationCount`, `decision.taskReconciliationCount`, and `decision.excludedByRule`. A run with no suggestion operation is not necessarily a no-op: `decision.suggestionResolutionCount`, `decision.taskCompletionCount`, `decision.suggestionMergeCount`, and `decision.replyDraftCount` report work Kernel did instead of drafting a new card.
4. Use `GET /inbox-analysis-history/{analysisRunId}` for one exact result and `/inbox-sources/{sourceId}/rules` when current routing context is also relevant.

Analysis history is intentionally sanitized. It includes sender/thread/message provenance and a bounded decision summary, but never retained message bodies, evidence, prompts, drafts, model usage, provider response metadata, or raw errors. Treat summaries and sender/subject metadata as private work data. If the public endpoint is unavailable in the deployed contract, report that limitation instead of inspecting the production database or using an internal route.
