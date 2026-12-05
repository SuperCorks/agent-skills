---
name: html-report-builder
description: Build, validate, publish, and locally edit self-contained HTML reports and slide decks from a shared component library and templates (plan, findings report, stakeholder brief, slides), including a point-and-click editor with AI rewrites, and deliver a report as a Google Doc that agents then edit in place. Use for investigation, analysis, QA, audit, and incident reports, stakeholder or client briefs, presentation decks, editing an existing HTML report, reports a client wants as a Google Doc, and as the rendering layer for html-plan; use html-plan itself for planning requests.
---

# HTML Report Builder

Write concise reports as plain semantic HTML using a shared component vocabulary, then let the builder inline the CSS and JavaScript runtime. Keep the visual language familiar; choose the content and sequence for this reader and purpose.

In the commands below, `$HRB` is this skill's folder (for example `~/.agents/skills/html-report-builder` or `~/.claude/skills/html-report-builder`).

## Workflow

1. **Shape the report before choosing markup.** Identify the reader, the question it must answer, and any decision or action needed. Sketch the shortest outline that covers those needs. Use relevant earlier revisions and feedback to anticipate factual questions; see `references/writing.md`. An outline is working material, not another deliverable.
2. **Pick a starting template** from `assets/templates/` using `references/templates.md`:
   - `plan.html`: implementation, QA, rollout, architecture, or design plans (the `html-plan` skill decides the content).
   - `findings.html`: investigations, diagnoses, analyses, QA runs, audits, incidents.
   - `brief.html`: stakeholder or client briefs, vision documents, executive summaries.
   - `slides.html`: presentation decks (executive briefings, client pitches, CEO or CTO decks). Also read `references/slides.md`.
3. **Read** the template, `references/components.md`, and `references/writing.md` (plus `references/slides.md` for a deck). For additional sections or slides (charts, funnels, phases, a team slide), pick from the catalogues and read only the entries you need in `references/section-templates.md` or `references/slide-templates.md`. These are layout examples, not a checklist of content to include.
4. **Write the report** as one `.html` file:
   - Inside a repository, prefer `docs/plans/YYYY-MM-DD-<slug>.html` for plans and `docs/reports/YYYY-MM-DD-<slug>.html` for other reports; otherwise use the workspace's `outputs/` folder.
   - Keep the template's `<head>` and `<html>` attributes. Add, reorder, merge, or omit sections and slides to match the outline; none of the starter sections is mandatory. Use meaningful ids in a new report; preserve existing ids when revising a shared one. Replace every `<!-- guide: -->` comment with content or delete the block.
   - Give each fact one main home. Remove repeated summaries, empty sections, and generic background; retain the evidence and caveats needed to assess the conclusion. Questions for the reader belong only where an unresolved choice needs their input.
   - Use only the documented classes. Write no CSS or JavaScript, except mockup styles in one `<style>` whose selectors all use `.mock-*` classes.
   - Put images in a sibling `<slug>.assets/` folder and reference them with relative paths.
5. **Build** in place (refreshes the runtime and table of contents, inlines local images, then validates):

   ```bash
   node "$HRB/scripts/report.mjs" build path/to/report.html
   ```

   Fix every `ERROR`. Treat each `WARNING` as a prompt to fix or consciously accept. Building twice changes nothing, and building an older report upgrades its runtime. The build also writes Kernel's document markers (see Publishing) and gives every section, slide, figure, and question card without an `id` one from its heading, in the file itself; keep ids once written, even when a heading changes, and never renumber them.

   Charts and diagrams: the first build of a report that has them downloads the pinned Plotly and Mermaid once (hash-checked, cached in `~/.cache/html-report-builder`). The build then draws each chart's print snapshot and each diagram in a headless browser: the installed Chrome, or Playwright's Chromium, which it downloads once (about 100 MB) on machines without Chrome. It redraws only what changed (`--redraw` redraws everything) and inlines Plotly only into reports with charts. Without a network or a browser, the build still finishes and says what it skipped.

   Code blocks: write `<pre><code class="language-sql">` (any highlight.js common language, or `language-text` for plain output). The build colours each block for its language with the pinned highlight.js, downloaded once into the same cache and run without a browser, labels it with the language, and recolours only blocks whose text changed. See Code blocks in `references/components.md`.

   Brand kits: for a report or deck built for a Kernel task, `GET /api/v1/tasks/{taskId}/brand-kit` with the `kernel` skill's auth, save the response as JSON, and build with `--brand <file>`. The build inlines the kit's stylesheet (`<style data-kernel-brand>`), puts its logo in the hero or cover, and draws charts and diagrams in its colours and font; later builds without `--brand` keep it, and `--brand none` removes it. A response with `"kit": null` means the task has no brand. When Kernel's upload checks report `brand_outdated`, fetch the kit again and rebuild with it.
6. **Review content and presentation.** Before the first handoff of a report, brief, or deck (not a plan, which `plan-review` covers), check every factual claim with `claim-audit` when it is installed; otherwise list each claim with its source and drop or reword what you could not confirm. Its independent check runs before the first share, as `claim-audit` describes. Read the opening, headings, and conclusion for repetition, missing explanations, and unnecessary sections. For a deck, judge the visible slides separately from the notes. When a browser tool is available, check desktop (about 1280 px) and mobile (390 px) widths, both color schemes if the report has mockups, and the console.
7. **Hand off** with the file path and a short summary; mention open questions only when any remain. When the user will review the report, offer the local editor (below) so they can fix wording, answer question cards, and rewrite sections in place.

## Revising a report

- If `<report>.gdoc.json` sits beside the report, the report was handed over to a Google Doc and the Doc is the source: revise it with `gdoc.mjs outline` and `gdoc.mjs edit` (see Google Docs delivery), not by editing the HTML.
- Run `node "$HRB/scripts/report.mjs" outline <file>` first. It lists each section's line range and size, every question with its answer, every finding, and every open review comment with the section and line it is pinned to, so you can read and edit only the sections that change.
- Lines containing `data-hr-runtime` or `data-hr-generated` are generated (the runtime, the inlined Plotly, chart snapshots, drawn diagrams, and the brand logo), as is the brand kit's `<style data-kernel-brand>` in the head; never edit them, and skip them when reading. They and inlined images make some lines very long, so read line ranges with truncated lines, for example `sed -n '120,180p' report.html | cut -c1-400`. To change a chart or diagram, edit its JSON or Mermaid source and rebuild.
- Keep every id as it is so answers and comments stay attached; a new block gets a new id rather than renumbering the others. Then rebuild.
- Answers the reader typed into `.answer` slots appear in `outline`; fold them into the decisions.
- Before handing back a revision of a report, brief, or deck, audit the claims it adds or changes (`claim-audit` when installed) and check it against the report's `locked-wording.md`, so corrected wording does not return. Record any wording the user corrects there. The file lives beside the report, or in `~/.claim-audit/<project>/<report>/` when the report sits in a client repository (`claim-audit` describes this notes folder).
- Rewrite affected passages into the current account instead of appending successive updates beside old recommendations. Distinguish settled, deferred, and still-open decisions; preserve their anchors and feedback. Prior versions hold the history unless the reader needs a short change note.
- For a report shared through a Kernel link with feedback, readers' answers and comments live in Kernel, not in the file: list the file's open feedback with the Kernel Agent API (`GET …/feedback?status=open`), fold the answers into the decisions and make the requested changes, rebuild, export, and upload the result as a new version of the same Kernel file, then reply to each thread and resolve it there (see the `kernel` skill).
- Review comments are requests from the reader: make the change, then answer each one in the comment store after `</main>` by adding `<p data-by="Codex" data-at="2026-10-09T16:00Z">What changed.</p>` to its `<article data-hr-thread>` (use your own agent name and the current UTC time), and add `data-status="resolved"` when it is done. Never edit or remove the reader's own entries, and keep each pinned element's `data-hr-comment` attribute.

## Local editor

The editor opens a report in the browser with point-and-click editing, deletion, and an AI rewrite button. It works on any HTML report, not only builder reports, and saves straight into the file.

```bash
node "$HRB/editor/report-editor.mjs" path/to/report.html [--provider codex|openrouter] [--model gpt-6-luna] [--effort low] [--author "Name"] [--voice beatrice_32] [--port 0] [--no-open]
```

- Start it as a background process; it prints a tokenized `http://127.0.0.1:<port>/?t=...` link and opens the browser. It serves only that one report (and files beside it) on 127.0.0.1. Stop it with Ctrl+C or by ending the process.
- Click any paragraph, list item, heading, table cell, tile, or `.answer` slot to edit its text; Enter saves, Shift+Enter adds a line break, Esc cancels. Only that element's bytes change.
- Click beside the text (a card's padding, the gap between paragraphs) to select the card, list, or section around it. **Delete** (or the Delete key) removes the highlighted section, card, table row, list, tile, figure, or paragraph; hovering the button outlines exactly what will go. Wrappers left empty go with it, a slide takes its speaker notes, and links elsewhere that pointed into it become plain text. The page title, section headings, table cells, and `.answer` slots cannot be deleted on their own.
- Select a block, widen the scope with the labels in the toolbar (for example to the whole card or section), and press **Rewrite with AI** (Cmd+K). The proposal is validated (same element and ids, no scripts or unknown markup; images, code, and mockups are protected), previewed in place with a word diff, and written only on **Accept**. Undo and Redo cover every save.
- **Comment** (or C), then click anywhere on the report, including a spot on a screenshot or chart, to pin a review comment there. Pins open threads to reply, resolve, reopen, or delete; **Comments** lists them all, with resolved ones behind "Show resolved". Comments save into the report file (a hidden store after `</main>`, with the pinned element marked by `data-hr-comment`), stay hidden when reading, printing, or presenting, follow their element through text edits and AI rewrites, and stay listed as detached when their part is deleted. The author is `--author`, else git's `user.name`.
- **Listen** (or R, or the ▶ beside any section heading or slide) reads the report aloud from that section and carries on to the end, highlighting the section and, as in t3code, the words being spoken; on a deck each slide is read with its speaker notes. [ and ] skip sections, the speed button cycles 1 to 1.5×, and editing, the AI panel, or presenting pause it. Each section is first rewritten into a spoken script by the editor's AI provider (tables row by row, code and charts described), then voiced by Speechify Simba 3.5 (`SPEECHIFY_API_KEY` from the environment, `~/.config/html-report-editor/.env`, or the login shell; voice `--voice` or `SPEECHIFY_VOICE_ID`, default `beatrice_32`). The next section's script is prepared while one plays, and its audio is bought only in the last 20 seconds. Scripts and audio are cached in `~/.cache/html-report-editor/read-aloud` (512 MB). Without a working key or credits, the player says why and offers Check again. Read aloud sends section text to Speechify and the AI provider; keep that in mind for confidential client reports.
- AI defaults to the Codex CLI on the user's ChatGPT login with `gpt-6-luna` at `low` effort (about 5 to 10 seconds per rewrite, no API cost). If `codex` is missing or logged out, it falls back to OpenRouter (`openai/gpt-6-luna`) when `OPENROUTER_API_KEY` is set. Change provider, model, and effort from the toolbar; they persist in `~/.config/html-report-editor/config.json`.
- The first save backs up the original to `~/.cache/html-report-editor/`. If an agent changes the file while it is open, the page reloads; edits based on an old version are refused instead of overwriting.

After the user has worked in the editor, run `outline` before revising: it shows their answers and open comments, and every edit is already in the file.

## Publishing

Local reports are single files with images inlined. Published reports use image references instead:

```bash
node "$HRB/scripts/report.mjs" export path/to/report.html --out /tmp/<slug>-publish
```

This writes `<slug>.html` plus `<slug>.assets/` without any review comments, and checks the copy. For a PDF, run `report.mjs pdf <file>`: it prints a copy without review comments in a headless browser, with charts as vector snapshots (reports on Letter, or `--size A4`; decks one slide per page). `check` warns when a client report still stores comments, since sharing the file itself would share them. Upload the whole folder with `publish-artifacts` (as a directory) or to Kernel (the HTML as the file, each asset as a supporting file at its relative path). Built reports follow [Kernel's document contract](https://app.krnl.work/api/document-contract.md) (kind on `<html>`, marked slides and question cards, stable ids), so Kernel keeps comments and answers on their blocks across versions. On Kernel, set the link's `feedback` to `read` (the report only, no feedback), `view` (readers also see the link's comments and answers), or `post` (readers add their own through answer and comment controls Kernel adds to the page); feedback is kept per link. Every report link also gives readers an Options menu to download the report as HTML (a zip with its assets) and as a PDF that Kernel prints from the page on its server with its print styles, so keep the print CSS right: charts as static snapshots, light diagrams, nothing a reader needs hidden in print. When the user opens their own report link in a browser where they use Kernel, the page opens as its author, so they can reply to and resolve feedback there. Keep ids stable across versions so comments and answers stay attached.

## Google Docs delivery

When a client wants a Google Doc to edit and comment on instead of a Kernel link, build and review the report as usual, then write it into a Doc with `scripts/gdoc.mjs`. Read `references/google-docs.md` first. In short:

- Ask the user which Google account (a `gswitch` alias such as `sim` or `rk`), Drive folder, and recipients to use; never guess them for a client.
- `gdoc.mjs create report.html --account <alias> [--folder <id>]` writes the Doc once and records it in `report.gdoc.json`. From then on the Doc is the source: agents and the client both edit it, and the HTML is only the first draft. Every section, question, finding, and figure becomes a named range `k_<id>`, CSS-only labels become text, and charts, diagrams, and mockups become images. Decks are refused.
- `gdoc.mjs share report.html --to a@client.com` adds editors without an email unless `--notify`; attach the Doc's URL to the Kernel task under the `task_attachments` preset.
- Each round's new or changed claims get the same audit as a revision (see Revising a report). When a browser tool is available, check the result in the Google Docs editor, not only in a PDF export: images and layout can differ.
- For each round, run `gdoc.mjs outline report.html` (sections, handles, open comments and suggestions, answers), then `gdoc.mjs edit report.html --ops ops.json`. Operations are `replace-text`, `set-paragraph`, `insert` (report components as HTML), `delete`, `replace-section`, `set-answer`, `replace-image`, `accept`/`reject`, `comment`, and `reply`. Edits go in as suggestions unless `--direct`.
- Comments and replies reach the client, and Google emails them. Draft them in the user's voice (with the `my-voice` skill when available) with the Doc link; `edit` refuses them without `--outbound`, which is only for wording the user approved.
- `gdoc.mjs snapshot report.html --out copy.pdf` (or `.docx`, `.md`) exports a fixed copy for Kernel or a client.

## Presenting decks

A `slides` report opens as stacked 16:9 slides with speaker notes under each one. Press P (or click Present) to present: arrows move, N shows notes, F toggles fullscreen, Esc exits. On phones and tablets, swipe or tap to move and use Back to exit. `report.mjs pdf deck.html [--skip s3,s7]` writes one slide per page without notes. Details are in `references/slides.md`.

## Keeping the templates current

The templates and references encode reusable corrections. When the user asks to improve the skill, update the relevant guidance or template in the skills source repository, then ensure the installation uses that source. Otherwise, ask before making shared guidance changes. Compare revisions with their feedback: a newer upload alone is not evidence of approval. Keep client facts and report-specific feedback out of shared instructions; do not turn one document's section order into a universal rule.

## Rules

- Self-contained: no CDN scripts, web fonts, remote images, iframes, or network calls (the build inlines Plotly into reports with charts). External hyperlinks are fine.
- Every `<main>` section has an `id` and an `<h2>`; the TOC is generated from them.
- Question cards are optional and reserved for decisions requiring reader input: ids `q1`, `q2`, ... in order in a new report (never renumber a shared one), full-sentence titles ending in `?`, a `.rec` when there is a recommended answer, and an empty `.answer` slot for unanswered questions. Preserve actual recorded answers on revisions.
- Client reports (`data-audience="client"`) contain no `.internal` blocks, evidence pills, task IDs, tool names, or provenance notes; `check` enforces the first two.
- Do not copy component CSS into a report or invent classes. If a needed component is missing, use the closest existing one and mention the gap in the handoff.

## Commands

| Command | Purpose |
| --- | --- |
| `report.mjs build <file> [--redraw] [--brand kit.json\|none]` | Refresh runtime CSS/JS and TOC, colour code blocks, draw chart snapshots and diagrams, inline local images, apply or remove a Kernel brand kit, validate |
| `report.mjs check <file> [--json]` | Validate only |
| `report.mjs outline <file> [--json]` | Section map, questions with answers, findings, review comments |
| `report.mjs export <file> --out <dir>` | Publish copy with images as files |
| `report.mjs pdf <file> [--out file.pdf] [--skip s3,s7] [--size Letter\|A4]` | Print to PDF without review comments (decks: one slide per page, notes hidden) |
| `gdoc.mjs create <file> [--account a] [--folder id] [--title t] [--dry-run]` | Write the report into a new Google Doc, which becomes the source (`<file>.gdoc.json`) |
| `gdoc.mjs outline <doc> [--section id] [--json]` | Read the Doc: sections, handles, comments, suggestions, answers |
| `gdoc.mjs edit <doc> --ops ops.json [--direct] [--outbound] [--dry-run]` | Apply operations, as suggestions unless `--direct` |
| `gdoc.mjs share <doc> --to emails [--role writer\|commenter\|reader] [--notify]` | Add people (no email unless `--notify`) |
| `gdoc.mjs snapshot <doc> --out file.pdf\|.docx\|.md` | Export a copy |

Maintainers: `tests/gdoc.test.mjs` checks the Google Docs track against an in-memory Doc that follows the API's index rules (`tests/fixtures/fake-docs.mjs`); after changing `gdoc-*.mjs`, also run one live `gdoc.mjs create` and `edit` round on a scratch Doc. Run `node --test tests/*.test.mjs` and `NODE_PATH=<dir containing playwright> node tests/browser.cjs` from this folder after changing the runtime or editor (read aloud runs against `tests/fixtures/fake-speechify.mjs`, never the real API); set `HR_CORPUS_LIST` (a file of report paths) to add the real-report corpus checks. `node tests/gallery.mjs` writes a component gallery for visual review. Classes in `assets/report.css` are append-only.
