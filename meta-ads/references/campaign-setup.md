# Campaign setup, learning and attribution

## Choosing the optimization event

- Meta credits conversions only within **7 days of the click** (plus 1 day after a view when view-through is on). Optimizing on a step that usually happens later (a sale weeks after a consult, a paid membership) gives the ad set almost nothing to learn from. Use the latest step that reliably happens within 7 days, and report the later outcome.
- Pick the event by **what it predicts**, not only how often it fires. A contact-shared step inside a booking widget can predict bookings far better than a general contact form.
- **Volume:** about 50 optimization events per ad set per week to exit learning. Thinner ad sets stay "Learning limited" and swing. When volume is short, consolidate ad sets or optimize on an earlier step; don't expect months of history to make 1–2 events a week stable.
- **Plain events beat composites.** A blended "qualified" score, weighted values, or one custom event firing on several unrelated actions optimize worse than one real step.
- Meta only lets an ad set optimize on an event the dataset has already received; send a test conversion first.
- **Don't launch on link clicks** to gather data: it attracts accidental and bot traffic. If a new event hasn't fired yet, treat a link-click start as a short bridge with a switch date.

## Learning

- Significant edits restart learning: optimization event, bid strategy, creative, targeting, and large budget changes. Batch changes and then leave the ad set for at least 7 days and roughly 50 events before judging.
- Learning is per ad set: a shared event doesn't let one ad set learn from another's conversions.
- Disabling an event that no ad set uses doesn't reset learning.

## Structure

- **Consolidate for signal.** Splitting by product and location can leave every ad set with a handful of events a week. Fewer ad sets across locations reach the volume threshold.
- Consolidation helps through volume, not CPM: ad sets from the same account don't bid each other up, because Meta enters only one of them in a given auction.
- **Advantage+ audience** treats custom audiences as suggestions, so a "retargeting" ad set with audience expansion on is really prospecting. Turn expansion off when the audience must be strict.
- Narrow layered targeting (education, income on top of interests) raises CPM sharply on small audiences. Broaden age ranges and drop layers before raising budget.
- **Audience Network** often brings cheap, low-intent clicks. Turn it off unless the account's own data shows outcomes from it.
- Never let website ads and Instant Form ads share a post: a reused post keeps its form button and mixes the two.

## Conversion location

- An ad set's **conversion location** (Website, Website and in store, Instant forms, and so on) and optimization goal **can't be changed after publishing**. The attribution setting can.
- Physical-store events are only counted as results for ad sets whose location includes in store. A Website-only ad set gets no credit for offline sales even when Events Manager receives them.
- To change what a live campaign optimizes on: change what feeds the event at the source (the CDP mapping), or build a new campaign or an A/B test, let it learn, then turn the old one off. Write down a baseline, a read date after learning, and a rollback trigger first.

## Attribution settings

- The default and longest optimization window is 7-day click; view-through (1-day view, engaged-view) is an attribution setting, not a pixel vs server matter.
- View-through can make Meta claim 2–3× what clicks show. Compare results under 1-day click when judging incrementality, and say which window a number uses.
- Long sales cycles (weeks) mean most outcomes fall outside the window; measure how many land inside it using the click time in `fbc`.

## Budgets and creative

- Start modestly (for a single local practice, around $150 a day) and raise budget at most about once a week; large jumps restart learning.
- Very small budgets ($5–20 a day) can still build data for a simple goal, but expect slow learning.
- At small spend the lever is creative volume, not settings: many angles times formats, with landing pages to match. Keep about 3–6 ads per ad set; larger accounts need many live ads.
- Use the Meta Ad Library to collect reference ads in the vertical before briefing creative.
