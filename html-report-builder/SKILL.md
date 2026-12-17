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
   - Write a descriptive `<title>` and a shareable opening `<p class="lede">` in the hero or cover. Build and export copy that paragraph as plain text into `<meta name="description">` for the link subtitle. For different preview wording, supply your own description in the first 64 KiB of `<head>`, before styles and fonts. See [link previews](references/publishing.md#link-previews).
   - Give each fact one main home. Remove repeated summaries, empty sections, and generic background; retain the evidence and caveats needed to assess the conclusion. Questions for the reader belong only where an unresolved choice needs their input.
   - Use only the documented classes. Write no CSS or JavaScript, except mockup styles in one `<style>` whose selectors all use `.mock-*` classes.
   - Put images in a sibling `<slug>.assets/` folder and reference them with relative paths.
5. **Build** in place (refreshes the runtime and table of contents, inlines local images, then validates):

   For charts, diagrams, code highlighting or a Kernel task's brand kit, read [build options](references/build-options.md).

   ```bash
   node "$HRB/scripts/report.mjs" build path/to/report.html
   ```

   Fix every `ERROR`. Treat each `WARNING` as a prompt to fix or consciously accept. Building twice changes nothing, and building an older report upgrades its runtime. The build also writes Kernel's document markers (see Publishing) and gives every section, slide, figure, and question card without an `id` one from its heading, in the file itself; keep ids once written, even when a heading changes, and never renumber them.

6. **Review content and presentation.** Before the first handoff of a report, brief, or deck (not a plan, which `plan-review` covers), check every factual claim with `claim-audit` when it is installed; otherwise list each claim with its source and drop or reword what you could not confirm. Its independent check runs before the first share, as `claim-audit` describes. Read the opening, headings, and conclusion for repetition, missing explanations, and unnecessary sections. For a deck, judge the visible slides separately from the notes. When a browser tool is available, check desktop (about 1280 px) and mobile (390 px) widths, both color schemes if the report has mockups, and the console.
7. **Hand off** with the file path and a short summary; mention open questions only when any remain. When the user will review the report, offer the local editor (below) so they can fix wording, answer question cards, and rewrite sections in place.

## Revising a report

- If `<report>.gdoc.json` sits beside the report, the report was handed over to a Google Doc and the Doc is the source: revise it with `gdoc.mjs outline` and `gdoc.mjs edit` (see Google Docs delivery), not by editing the HTML.

For HTML revisions, follow [the revision workflow](references/revision.md) for outlines, generated content, stable ids, claim checks and feedback in the file or in Kernel.

## Local editor

See [local editing](references/local-editor.md) for startup, AI rewrites, comments, read aloud and recovery. Read aloud sends section text to Speechify and the AI provider; keep that in mind for confidential client reports.

After the user has worked in the editor, run `outline` before revising: it shows their answers and open comments, and every edit is already in the file.

## Publishing

Read [export, Kernel feedback, PDF and deck presentation](references/publishing.md) before handoff. Sharing the working file itself would also share any stored review comments.

## Google Docs delivery

When a client wants a Google Doc to edit and comment on instead of a Kernel link, build and review the report as usual, then write it into a Doc with `scripts/gdoc.mjs`. Read `references/google-docs.md` first. In short:

- Ask the user which Google account (a `gswitch` alias such as `sim` or `rk`), Drive folder, and recipients to use; never guess them for a client.
- `gdoc.mjs create report.html --account <alias> [--folder <id>]` writes the Doc once and records it in `report.gdoc.json`. From then on the Doc is the source: agents and the client both edit it, and the HTML is only the first draft. Every section, question, finding, and figure becomes a named range `k_<id>`, CSS-only labels become text, and charts, diagrams, and mockups become images. Decks are refused.
- `gdoc.mjs share report.html --to a@client.com` adds editors without an email unless `--notify`; attach the Doc's URL to the Kernel task under the `task_attachments` preset.
- Each round's new or changed claims get the same audit as a revision (see Revising a report). When a browser tool is available, check the result in the Google Docs editor, not only in a PDF export: images and layout can differ.
- For each round, run `gdoc.mjs outline report.html` (sections, handles, open comments and suggestions, answers), then `gdoc.mjs edit report.html --ops ops.json`. Operations are `replace-text`, `set-paragraph`, `insert` (report components as HTML), `delete`, `replace-section`, `set-answer`, `replace-image`, `accept`/`reject`, `comment`, and `reply`. Edits go in as suggestions unless `--direct`.
- Comments and replies reach the client, and Google emails them. Draft them in the user's voice (with the `my-voice` skill when available) with the Doc link; `edit` refuses them without `--outbound`, which is only for wording the user approved.
- `gdoc.mjs snapshot report.html --out copy.pdf` (or `.docx`, `.md`) exports a fixed copy for Kernel or a client.

## Keeping the templates current

The templates and references encode reusable corrections. When the user asks to improve the skill, update the relevant guidance or template in the skills source repository, then ensure the installation uses that source. Otherwise, ask before making shared guidance changes. Compare revisions with their feedback: a newer upload alone is not evidence of approval. Keep client facts and report-specific feedback out of shared instructions; do not turn one document's section order into a universal rule.

## Rules

- Self-contained: no CDN scripts, web fonts, remote images, iframes, or network calls (the build inlines Plotly into reports with charts). External hyperlinks are fine.
- Every `<main>` section has an `id` and an `<h2>`; the TOC is generated from them.
- Question cards are optional and reserved for decisions requiring reader input: ids `q1`, `q2`, ... in order in a new report (never renumber a shared one), full-sentence titles ending in `?`, a `.rec` when there is a recommended answer, and an empty `.answer` slot for unanswered questions. Preserve actual recorded answers on revisions.
- Client reports (`data-audience="client"`) contain no `.internal` blocks, evidence pills, task IDs, tool names, or provenance notes; `check` enforces the first two.
- Do not copy component CSS into a report or invent classes. If a needed component is missing, use the closest existing one and mention the gap in the handoff.

## Commands

See the [command reference and maintainer tests](references/commands.md) for report and Google Docs options.
