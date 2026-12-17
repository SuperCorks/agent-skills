## Review packs

When you finish a task's work, submit its review pack before the work summary, including when the work was merged or shipped without waiting for review: the pack is the record of what was done and how to check it. A Track launch puts its pack in the Track proof's `reviewPack` instead, whatever `work_summaries` says (the Agent API guide's "Private sprint proof"). Otherwise the pack follows `work_summaries`, or the organization contract's answer: under `ask`, show the pack with the summary you propose (`--dry-run` prints it); under `off`, skip it. Its captures are task attachments under `task_attachments`; when that is `off`, use steps, links and before/after text only.

Skip the pack only when the work is small or needs no review: a typo or copy fix, a dependency bump, a lookup or an answer with nothing to check. Say "No review pack: <reason>" in the work summary.

Write for someone who hasn't read the task, its comments or the code, and who reviews results, not file changes. `summary` is two paragraphs in the product's terms: `Asked:` (what was requested) and `Done:` (what changed, and where it shipped). `questions` holds only decisions the user must make; `decisions`, `risks` and `followUps` hold the choices you made without asking, what is left or risky, and new follow-ups. Add `pullRequests`, `commits` that no listed pull request contains, `tags`, `checks`, `deployment` once it is live, and `revision`, the full commit the pack shows. File and function names stay in the pull request.

### Choose the evidence

Each item, most important first, is one thing to look at. Write its `look` (what to check and what they should see) before you capture anything, then add what lets the reviewer judge it without running the app. You choose what to add; when you're unsure whether more would help, ask the user.

- **Every item:** `verification`, `passed` or `failed` with how you saw it, or `unverified` with why. Never drop an item because you couldn't check it.
- **Anything a reviewer can repeat:** `steps`, where to start and the actions in order. A bug fix leads with them.
- **A visible change:** `views`, one per layout, each with a before and an after: `Desktop · 1440` and `Phone · 390`, plus a theme or state when the change depends on one.
- **A flow, animation or timing:** a `walkthrough` video before and after, with chapters linked to the items they show.
- **An architecture or data-flow change:** `diagrams` in Mermaid, with `:::new`, `:::retired` and `:::changed` on the parts that moved.
- **A change too large to judge from its items:** an `explainer` video (`explainer-video`). Skip it for anything smaller.
- **A report, audit or plan:** the file itself, as a `document` in the item's `files`.
- **Output with nothing to see:** `before` and `after` in words for the same input, or a `link` to the run.

### Capture

- Drive the app as a user would: click, type and navigate. Never force a state with injected script. If you can't reach a state, mark the item `unverified` and say why.
- Take the before on the base revision, before you edit or from a second worktree, and the after on the final revision. Retake any capture a later commit changes, and set each capture's `revision` to the commit it shows.
- Compare like with like: the same width, data, state and scroll position on both sides.
- Use synthetic or redacted data, never customer data or credentials. Kernel can't scrub a picture.
- When the work has a PR, reuse its captures rather than taking them twice. They reach the pack as task attachments, never as GitHub image links, which Kernel refuses.

### Submit

Write the pack as JSON with a local path wherever a capture goes, and submit it with `scripts/review-pack.mjs`. It checks every file before uploading anything and reuses files already on the task. A changed file that this pack uploaded before becomes a new version of that attachment, unless the attachment has a public link. The script remembers its uploads in `<pack>.uploads.json` beside the pack, so leave that file there. It sends the pack's `version` as read before uploading, and stops when someone changes the pack meanwhile: read the pack in Kernel and run it again. Run it through `zsh -lic` when `KERNEL_AGENT_API_KEY` isn't in the process.

```bash
node <kernel skill>/scripts/review-pack.mjs submit KRN-163 review-pack.json --dry-run
node <kernel skill>/scripts/review-pack.mjs submit KRN-163 review-pack.json
```

```json
{
  "revision": "<final commit>",
  "reviewPack": {
    "summary": "Asked: …\n\nDone: …",
    "items": [{
      "title": "…",
      "look": "…",
      "steps": { "where": "…", "actions": ["…"] },
      "views": [{
        "label": "Desktop · 1440",
        "before": { "path": "shots/desktop-before.png", "revision": "<base commit>" },
        "after": { "path": "shots/desktop-after.png", "revision": "<final commit>" }
      }],
      "verification": { "result": "passed", "how": "…" }
    }],
    "questions": []
  }
}
```

A capture is a path relative to the pack file or `{path, kind?, caption?, revision?, milliseconds?}`; the script infers the kind and puts the attachment's `{id, version, kind}` in its place. An item's single `file` keeps its older shape, a screenshot or video with `milliseconds` at most: put a capture with a caption or revision in the item's `views` or `files`. The script prints the pack's `url`: give it to the user with the work summary. On a refusal it prints Kernel's error. A failed submission doesn't block anything else: say in the work summary and your reply that it failed, with that error.

When you address requested changes, or a new commit changes the result, retake what changed and submit again. Requested changes reach you as a message in the thread; `state` is `changes_requested` until you resubmit.
