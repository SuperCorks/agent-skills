### Publishing a file

When asked to share a file publicly through Kernel, publish it on the task, project, or
organization it belongs to:

1. Upload the file as a task attachment or an organization or project file. Kernel reads what an
   HTML file is from its markup: `html-report-builder` reports and slide decks and
   `user-journey-atlas` atlases are recognized, and anything else is `code`. To choose another
   kind, pass `htmlKind` (`deck`, `report`, `atlas`, or `code`) with the upload, or set it later
   with `PATCH` on the attachment or file; the kind decides how feedback behaves.
   - Hand-built HTML that Kernel will host declares its kind on `<html>` and follows Kernel's
     document contract (`/api/document-contract.md`, summarised in the "HTML documents Kernel
     hosts" section of Kernel's standalone skill); a hand-built deck uses the contract's slide
     snippet. Prefer `html-report-builder` and `user-journey-atlas`, which do this for you.
   - For the link preview, keep `<title>` and `<meta name="description" content="…">` early in `<head>`, before large styles, scripts or fonts. Kernel reads the first 64 KiB. The HTML Report Builder exports the opening `.lede` as the subtitle unless you provide a custom description. For hand-built HTML, use the public summary as escaped plain text. Kernel uses up to 1,000 characters and prefers `og:title` and `og:description` when present. Keep custom tags current on revisions.
   - For a video, send `title` and `description` with the upload, at most 199 characters each. They
     are what people read when the link is pasted into Slack or another app. The title says what the
     video is about, without a date, a version or the file name. The description says in one or two
     sentences what the viewer will learn. Kernel refuses a public link to a video that lacks either
     one (`422` `video_details_required`); add them with `PATCH` on the attachment or file and
     repeat the request. Kernel picks the preview frame and reads the length. To choose a clearer
     moment, send `posterMs`, in milliseconds. Anyone who sees the link sees all of this, so leave
     out private details. A new version keeps the title and description, so send them again when the
     content changed, and send `posterMs` again to keep choosing the frame.
   - Before building a report, deck, or atlas for a task, read `GET /api/v1/tasks/{taskId}/brand-kit`
     (the project's kit, else its organization's; `kit: null` means none), save it as JSON, and pass
     it to the builder with `--brand <file>`. Writing a kit (`PUT …/brand-kit` on an organization or
     project) follows `portfolio_pages`, like other organization and project page upkeep.
2. For an HTML or Markdown page with CSS, scripts, images, or data, upload each of those as a
   supporting file under the relative path the page uses, such as `css/app.css`. For a report
   built with `html-report-builder`, first run its `report.mjs export <report.html> --out <dir>`
   and publish the exported `<slug>.html` with each file in `<slug>.assets/` as a supporting file,
   so images are references rather than inlined data. For a catalog-layout atlas, publish
   `index.html` as the file and each `stories/*.html` page and asset as a supporting file at its
   path; every page then takes feedback. Once the page and all its supporting files are uploaded,
   read `GET …/attachments/{attachmentId}/checks` (or `…/files/{fileId}/checks`) and fix every
   problem before sharing (D-117); on `brand_outdated`, rebuild with the current brand kit and
   upload a new version.
3. Create a public link, with an optional `label` naming who it is for, and give the user the
   returned `url`. To give one recipient a fixed copy, pin the link with `fileVersion`. For an HTML
   report the recipient should answer or comment on, set `feedback: "post"` (or `"view"` to show
   feedback read-only); omit it to serve a plain file.

To update a file you already shared, upload a **new version** of the same attachment or file
(`…/attachments/{attachmentId}/versions/uploads` or `…/files/{fileId}/versions/uploads`), never a
new attachment: its links keep their URL and show the new version, unless pinned. Supporting files
carry forward to the new version; re-upload only the ones that changed, so earlier versions keep
theirs. Anyone with an enabled link can open the file without an account. HTML runs in a sandbox
without cookies or `localStorage`. Do not publish credentials or anything the user did not ask to share. Endpoints, limits,
and view counting are in the guide's "Public file links" section.

Readers of a report link with feedback pin comments to parts of the page and answer its question
cards; Kernel keeps them per link. `report_feedback` decides whether you offer to answer them
without a direct request; under every preset, show each reply and its thread and post only after
approval, because readers outside the workspace see it. To act on them,
`GET …/attachments/{attachmentId}/feedback?status=open` (or `…/files/{fileId}/feedback`) lists every link's open threads with the version each started on.
On a deck a comment stays on its slide; on an atlas a comment names its story page
(`anchor.page`), and each story's review notes, which readers write in the atlas's own notes box,
are an answer thread whose `questionId` is `story:` and the story id.
Revise the report and upload it as a new version; comments follow their element and answers their
question id. Then reply to each thread (`POST /public-links/{linkId}/feedback/{threadId}/replies`
with `{body}`) and resolve it (`PATCH /public-links/{linkId}/feedback/{threadId}` with
`{status: "resolved", version}`). Readers see your reply under your API key's name. Readers may also
resolve and reopen any thread and edit or delete their own entries, so list again right before you
act. To fix your own reply, `PATCH /public-links/{linkId}/feedback/{threadId}/entries/{entryId}` with
`{body}`; an owner entry's `author.mine` says whether you wrote it. Every report link (`read`,
`view`, or `post`) also gives readers an Options menu with the HTML (a zip with its supporting files)
and a PDF that Kernel prints on its server with the report's print styles; `read` offers the
downloads only. A workspace member who opens one of the workspace's report links where they use
Kernel manages its feedback in the page as its author. See the guide's "Feedback on report links"
section.

Some clients get a report as a Google Doc instead (`html-report-builder`'s `gdoc.mjs`, see its
"Google Docs delivery"). That Doc is the report's source from then on, and its comments and
suggestions stay in Google Docs rather than Kernel feedback. Attach the Doc's URL to the task as a
link attachment so it can be found, and read its feedback with `gdoc.mjs outline`. When the task
keeps a file of the deliverable, upload a `gdoc.mjs snapshot` PDF as a new version after each round.

### Organization and project pages

Each organization and project page has a fixed **Overview** (the record's `notes`), a fixed
**People** tab drawn from the people directory, a fixed **Files** tab, and Markdown tabs added as
documents. The convention is the added tabs **Dates** (current targets and dependencies, labeled
as targets rather than completion) and **Resources** (useful links). Pages that had a Markdown
People table keep it as **People notes** for prose about how to work with them; every person, role,
and way to reach them lives in the directory, not in a tab. Keep each concise; detailed investigations
belong in tasks, work notes, and files. Do not add or rename tabs unless the user asks.

LLM.txt is the briefing an agent receives in every task handoff for that organization or project,
alongside links to its tabs and files; the handoff does not include Overview. Write it for an agent
starting a task, not for a person maintaining the page:

- what the client or project is, in a line or two;
- systems and code: repositories, local checkout paths, deploy routes, and which account or
  provider gateway to use, pointing to each repository's `AGENTS.md` instead of copying it;
- who decides what;
- standing guardrails and business rules that are easy to get wrong.

Keep out tab-maintenance rules, research-provenance notes, dated status snapshots, and links to
the tabs, which the handoff already lists. A project's LLM.txt adds only what its organization's
does not already say. Read the current document and send its `version` when replacing it.

#### Keeping pages current

Apply `portfolio_pages` when work on a task turns up a lasting fact about its organization or
project that the page lacks or states wrongly: a new repository, checkout path, or deploy route; a
person's role or who decides something; a changed target date or dependency; a useful link; or a
lasting document such as a contract, specification, or brand guide. Put each fact where it belongs:

- Overview (the record's `notes`) for the human README: what it is and its current shape;
- LLM.txt for agent briefing content, under the rules above;
- the people directory for a person, their role on the organization or project, their emails,
  phone, Slack member, timezone, or where they work: find them first (`GET /people?query=` by
  name or email) and update that record or membership instead of creating a duplicate; add a new
  person only when nobody matches. Never set or change familiarity unless the user says how well
  they know someone. When someone leaves an organization or project, mark that role former
  (`PATCH /person-memberships/{id}` with `endedOn`) instead of removing it, so history keeps it;
  archive the person only when they are out of the user's work entirely. Page people lists show
  current roles; add `include=all` to see former ones;
- the existing Dates or Resources tab for targets and links. Links to one session of a recurring
  meeting (its recording, recap, or transcript) go in that calendar event's notes
  (`PATCH /calendar-events/{eventId}/notes`), not on Resources, which keeps lasting references;
- Files for lasting documents. Upload a revised document as a new version of the existing file.
  Task-specific work output belongs on the task (see `task_attachments`), not here.

When you draft a message to someone in the directory, match their familiarity (read their person
record; task handoffs link each person rather than repeating their details): friendly is
first-name, warm and casual (French *tu*), neutral is plain and polite (French *vous*), professional
uses a formal greeting and sign-off (French *vous*); unset follows the conversation's tone. With
several recipients, the most formal wins.

Read the current Overview, tab, or LLM.txt and change only the lines the fact affects, keeping what
others wrote and the page's structure; send the current `version`. Update the project page when the
fact is specific to the project and the organization's when it applies across its projects. Do not
record dated status, progress, or anything that belongs in a work summary. Adding, renaming,
reordering, or removing tabs, deleting files or versions, and publishing a file still require a
direct request under every preset.

This list is not exhaustive. If what you need is missing, check the guide and OpenAPI contract in [Documentation and contract](../SKILL.md#documentation-and-contract) before telling the user it is unsupported.

The Agent API deliberately cannot administer API keys, OAuth grants, provider connections or synchronization, provider-owned calendar events, payer-side coverage edits (a client's master payer is set per client), fixed-fee conversion reviews, Inbox message content beyond what a suggestion review shows, or unrestricted analysis internals. Do not use signed-in/internal routes, direct database access, or provider gateways to bypass those boundaries.
