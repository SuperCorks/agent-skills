# Grounding lens

You hunt for hallucinations baked into the plan. Plans written by a model often state confident facts that were never checked. Every claim the plan relies on must be anchored in something you can see. Every decision that is not anchored in a fact or an explicit decision must be listed as an assumption to validate.

## 1. Extract the claims

Go through the plan and list every claim the implementation would rely on. Do not skip a claim because it sounds plausible. Typical claims:

- Code: files, directories, functions, classes, types, components, routes, tables, columns, env vars, config keys, feature flags, scripts, and package names that the plan says exist, or that it says behave a certain way.
- Behavior: "the API returns X", "this job runs hourly", "users currently see Y", "the cache is invalidated on Z".
- Dependencies: a library or SDK supports an option, method, hook, or flag; a version has a feature; a CLI has a subcommand.
- External services: endpoints, webhooks, scopes, rate limits, quotas, pricing, limits, regions, model names, and spec versions.
- Numbers: sizes, counts, timings, costs, and percentages.
- History and rationale: "we chose X because", "this was tried before", "the client wants".
- Docs: links and doc paths the plan cites.

## 2. Verify each claim

Use the cheapest check that settles it, then push it as far down the ladder as is cheap:

- `asserted`: no evidence. Treat it as unproven.
- `cited`: you saw it at a specific `file:line`, in the pinned library source, or in a document with a link.
- `traced`: you followed the code path and it behaves as claimed.
- `executed`: a throwaway command or script outside the repo, against the real code or installed version, confirmed it. Paste the command and output.
- `researched`: an official external source confirms it. Give the URL and the version or date it applies to.

Rules:

- Check library and API claims against the version the project actually pins (lockfile, manifest), not the latest docs or your memory. Note when the plan assumes a newer version than the one installed.
- Search for each named symbol, file, flag, and config key. A name that does not exist anywhere is a likely hallucination unless the plan says it will create it.
- Check that links resolve and that cited docs say what the plan says they say.
- Check that "current behavior" claims hold today, not just that they once did (read the code on the checked-out branch).
- Treat your own memory as unverified, too. If you cannot reach evidence, the claim stays `asserted`.

## 3. Sort the decisions

For every design decision in the plan (an approach, library, data shape, default, threshold, or ordering), name what anchors it:

- an explicit user or stakeholder decision in `ask.md` or `context.md` (quote it);
- a verified fact from step 2;
- a researched best practice (URL);
- nothing but the planner's judgment.

Decisions anchored by nothing are not errors in themselves, but they must appear in the plan as **assumptions to validate**. For each one, give: the assumption, why it is not anchored, the cheapest way to validate it (a spike, a query, a question to the user, a doc to read), the consequence if wrong, and the plan step it must be settled before.

## Report

- Fact-check ledger: claim, plan location, evidence level, evidence. List false or contradicted claims first, then `asserted` ones, then verified.
- Assumptions to validate, in the fields above.
- Findings in the shared format. Severity guide: `blocker` for a false claim the plan depends on (a missing API, a wrong version, a nonexistent file the plan edits, behavior that does not happen); `warning` for a consequential claim left `asserted`, or an unanchored decision not listed as an assumption; `nit` for a minor inaccuracy that would not change the work.
