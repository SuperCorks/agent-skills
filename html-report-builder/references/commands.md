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
