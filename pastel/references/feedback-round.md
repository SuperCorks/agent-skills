## Applying a feedback round

Use this workflow whenever the user asks to apply, review, or work through a reviewer's Pastel comments. Keep the round's files together in a review folder outside the repository, for example `~/.cache/pastel/<canvas-slug>-<YYYY-MM-DD>/review/`. Screenshots can show personal data and should not be committed.

### 1. Gather everything before deciding anything

- **Find the canvas.** Use the URL the user gave. Otherwise look in the Kernel task (description, links, attachments), then the organization or project page's Resources tab. Only then fall back to `list-canvases.js`, and ask if more than one canvas fits.
- **Read every open comment on every version.** Older versions can still hold open comments.

  ```bash
  node $PASTEL/scripts/read-comments.js --canvas-url URL --status active,in-progress,in-review > review/comments.json
  node $PASTEL/scripts/download-media.js --comments review/comments.json --out review/media
  ```

- **Look at every screenshot and attachment** (see [Screenshots and attachments](../SKILL.md#screenshots-and-attachments)). The actual request is often in the image.
- **Read the message that announced the round** (Slack, email) for urgency and for who is asking, for example "Martin is wondering...".
- **Map each comment to the code.** For each comment, find the code it touches and check whether the change already shipped: a comment can stay open after its fix went live.
- **Check recorded decisions.** Read the repository's `AGENTS.md` and design docs. An earlier owner decision can conflict with a comment.

### 2. Ask before changing anything

List what you would otherwise have to assume and ask the user in one batch, each question with a recommended answer. Ask about:

- product or design choices the comment leaves open (which approach, which data, how far "wherever it appears" reaches);
- comments that conflict with a recorded decision, a guardrail, or another comment;
- anything outside the repository or with outside effects, such as a new third-party data flow, a change in another team's code, or who keeps a shared element in sync;
- comments you think should not be done as written, and why.

Do not ask what the code, the comment, or its screenshot already settles. Record each question and the answer in `changes.json` under `decisions`; the report shows them as answered question cards.

### 3. Capture the "before" screenshots

Before editing anything, screenshot each commented element as it is now. Run the app from the base commit with the data you will also use afterwards: fixture or demo data, not live customer data. `capture.mjs` opens each comment's page at the reviewer's window width and crops to the element with some of the page around it. It finds the element by Pastel's selector, or else by the position Pastel recorded.

```bash
node $PASTEL/scripts/capture.mjs --comments review/comments.json --label before --out review/before \
  --origin http://localhost:3000 --targets review/targets.json --setup review/sign-in.mjs --project-dir <repo>
```

- `--origin` swaps the reviewer's host (often staging) for the local app. Without it, the script captures the reviewer's own URLs.
- `--setup` is a small module that signs in once per browser context, for example by driving the app's fixture sign-in; `--storage-state` reuses a saved Playwright sign-in instead. Mark comments on public pages `"auth": false` in `targets.json` so they are not redirected.
- `targets.json` overrides a comment's `url`, `selector`, `width`, `height`, or `mode` (`viewport` for page-level comments).
- Playwright is loaded from the project (`--project-dir`), so the skill installs nothing.

Open every image. `capture.json` records how each element was found; act on its warnings. A warning that the selector matched far from where the reviewer clicked means the crop is probably of the wrong element.

### 4. Work each comment

Make the changes in the repository with its own workflow (branch, tests, docs). As you finish each comment, record it in `review/changes.json`: an outcome, a one- or two-sentence description of the change, the files, and any note. The outcomes are `changed`, `already-done`, `partial`, `needs-decision`, and `not-changed`. The schema is in [references/report.md](report.md).

### 5. Capture the "after" screenshots

Run the same command with `--label after --out review/after`, with the same data and the same `targets.json`. Pastel's selectors are positional (`:nth-child(2) > :nth-child(4) > …`) and often break once the markup changes. Give each changed element a stable selector in `targets.json`, use it for both labels when you can, and re-capture "before" if you add one late. Compare each pair yourself with the comment and its screenshot. If the "after" does not do what was asked, keep working.

### 6. Build the report

```bash
node $PASTEL/scripts/build-report.mjs --dir review --out ~/.cache/pastel/<slug>-<date>/<date>-<slug>-feedback.html --build [--brand kit.json]
```

The report is an `html-report-builder` findings report and is internal by default. It contains:

- at a glance: counts and a table of every comment with its outcome;
- the decisions made before the work;
- one card per comment: its number linked to Pastel, the comment text, the reviewer's screenshot and attachments, the change, the files, and the before and after screenshots side by side;
- next steps, and how the screenshots were taken.

For a Kernel task, fetch its brand kit first and pass it with `--brand`. Fix every `ERROR` from the build. The one expected warning is the missing `#recommendation` section. Open the report at about 1280 px and 390 px wide. The components and how to edit the report by hand are in [references/report.md](report.md); the base template is [assets/feedback-report.html](../assets/feedback-report.html).

### 7. Attach the report to the Kernel task

When the work belongs to a Kernel task, attach the report through the `kernel` skill. The user asked for this as a standing part of this workflow, so the attachment needs no further approval. That approval covers only the attachment, not a public link, a lifecycle change, or other Kernel writes.

1. Export it: `node <html-report-builder>/scripts/report.mjs export <report.html> --out <dir>`.
2. Upload `<slug>.html` as a task attachment, with each file in `<slug>.assets/` as a supporting file at its relative path.
3. Read the attachment's checks and fix every problem (rebuild with the current brand kit on `brand_outdated`).
4. When you revise the report, upload it as a new version of the same attachment, never as a second attachment.

The task's review pack shows the same captures: each changed comment's before and after as a `views` pair labelled with the window width, and the report referenced by its attachment's `{id, version, kind: "document"}`. The `kernel` skill's review packs say when to submit it; its `scripts/review-pack.mjs` uploads the screenshots.

### 8. Hand off and offer the Pastel updates

Summarize the round per comment and link the report, the pull request, and the Kernel attachment. Then ask about Pastel. For example: "Move #34–#40 to In review once this is on staging?", or "Resolve them and start version 3.0?". Change statuses or create a version only after the user says so (see [Comment statuses](../SKILL.md#comment-statuses) and [Versions](../SKILL.md#versions)).
