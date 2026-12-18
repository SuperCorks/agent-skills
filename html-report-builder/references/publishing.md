## Publishing

Local reports are single files with images inlined. Published reports use image references instead:

```bash
node "$HRB/scripts/report.mjs" export path/to/report.html --out /tmp/<slug>-publish
```

This writes `<slug>.html` plus `<slug>.assets/` without any review comments, and checks the copy. For a PDF, run `report.mjs pdf <file>`: it prints a copy without review comments in a headless browser, with charts as vector snapshots (reports on Letter, or `--size A4`; decks one slide per page). `check` warns when a client report still stores comments, since sharing the file itself would share them. Upload the whole folder with `publish-artifacts` (as a directory) or to Kernel (the HTML as the file, each asset as a supporting file at its relative path). Built reports follow [Kernel's document contract](https://app.krnl.work/api/document-contract.md) (kind on `<html>`, marked slides and question cards, stable ids), so Kernel keeps comments and answers on their blocks across versions. On Kernel, set the link's `feedback` to `read` (the report only, no feedback), `view` (readers also see the link's comments and answers), or `post` (readers add their own through answer and comment controls Kernel adds to the page); feedback is kept per link. Every report link also gives readers an Options menu to download the report as HTML (a zip with its assets) and as a PDF that Kernel prints from the page on its server with its print styles, so keep the print CSS right: charts as static snapshots, light diagrams, nothing a reader needs hidden in print. When the user opens their own report link in a browser where they use Kernel, the page opens as its author, so they can reply to and resolve feedback there. Keep ids stable across versions so comments and answers stay attached.

## Link previews

Slack shows the report title on the card and the subtitle underneath. Kernel reads just the first 64 KiB of the exported HTML. Keep the title and description near the top of `<head>`, before embedded fonts, styles or scripts.

Build and export copy the hero or cover’s opening `p.lede` into a generated description tag. Edit the visible introduction to change both. To use a separate public summary, add your own tag beside the title, for example

```html
<title>December deployment report</title>
<meta name="description" content="All three exports are back online. Two customers still need to reconnect.">
```

An authored description replaces the generated one. If you use `og:title` or `og:description`, Kernel prefers that field. Use plain text, escape quotes and ampersands, and keep the most important point first. Kernel uses up to 1,000 characters. Choose wording anyone in a shared channel can read. When revising, update any custom tags too and upload the export as a new version of the same file to keep the public URL.

## Presenting decks

A `slides` report opens as stacked 16:9 slides with speaker notes under each one. Press P (or click Present) to present: arrows move, N shows notes, F toggles fullscreen, Esc exits. On phones and tablets, swipe or tap to move and use Back to exit. `report.mjs pdf deck.html [--skip s3,s7]` writes one slide per page without notes. Details are in `references/slides.md`.
