## GitHub pull request links

Apply `github_prs` after opening or pushing a pull request for work associated with a Kernel task.
Resolve the destination with the [association procedure](associations.md); link only ordinary tasks.

- `GET /integrations/github/tasks/{taskId}/pull-requests` first. Kernel automatically links pull
  requests that mention the task key, so skip the write when the pull request is already listed.
- `POST /integrations/github/tasks/{taskId}/pull-requests` with `{url}` in the
  `https://github.com/{owner}/{repo}/pull/{number}` form and an Idempotency-Key. Linking is
  idempotent and returns the existing link.
- Unlink through `DELETE /integrations/github/tasks/{taskId}/pull-requests/{linkId}` only when
  directly requested. Unlinking suppresses automatic re-linking; linking the URL again clears it.
- On `github_repository_not_connected` or `github_app_not_configured`, report that the GitHub App
  must be installed or refreshed in the signed-in Kernel UI; do not retry or work around it.
- Linking itself never changes task lifecycle. After the pull request is linked (or already listed),
  apply `in_review` to the [In review move](lifecycle.md). Pull request state, including
  merged, is not by itself evidence that the task is complete, and never a reason to drop it.
