# Conversion actions and goals

How Google decides what a campaign optimizes toward, and how to organize actions so each campaign gets a clean signal. Platform behavior changes; check Google's help pages before relying on a detail that matters for a decision.

## The pieces

- **Conversion action:** one thing that is counted, such as a website tag, a GA4 import, a call, or an offline upload. Each has a category, an ID, a count setting (One or Every per click), a value setting, an attribution model, and a lookback window.
- **Goal:** Google groups actions into goals by **category** (Purchase, Book appointment, Qualified lead, Converted lead, Contact, Submit lead form, and so on). The category is a label you choose for each action, but it decides which goal the action belongs to.
- **Primary vs secondary:** within a standard goal, primary actions feed bidding and the Conversions column; secondary actions are only reported (All conv.). This control exists only in standard goals.
- **Account-default goals** apply automatically to every campaign, including new ones. **Campaign-specific goals** override them for one campaign. A campaign can only choose goals, not individual actions.

## Why grouping matters

A campaign optimizing to a goal optimizes toward **every primary action in it**. If one category holds actions for different services (for example a cleaning booking and an aligner sale both in Purchase), every campaign targeting that goal optimizes toward both. Separate reporting columns do not fix this; the bidding signal is still mixed.

Fixes, in order of preference:
1. Give each service its own category so each campaign can target only its own goal.
2. When categories run out, use a custom goal (below).

## Custom goals

A custom goal is a named set of conversion actions applied to a campaign.

- **Every action in it is used for bidding**, even ones marked secondary. You cannot use primary/secondary to give a campaign a reporting-only signal.
- **One custom goal per campaign.** But one custom goal can contain several actions, so a campaign can still bid on, say, both a consult and a purchase. "Custom goals force you to pick one signal" is a common misreading.
- **Campaign-level only.** New campaigns don't inherit it; someone has to apply it each time.
- **Google's own warning** in the Goals page: custom goals "might make your bid strategy work less efficiently". Agencies tend to prefer standard goals for this reason and because Google's recommendations and audits assume them.
- Custom goals become the better tool when there are more services than sensible categories, because each service can then have its own goal regardless of category names.

Rule of thumb: with two or three services, standard categories plus primary/secondary give the most control. Revisit custom goals when a new service gets its own campaigns and would otherwise share a category with an existing one.

Note that account defaults have the same "manual per campaign" cost in reverse: if every category is an account default, a new campaign for one service optimizes toward every service's goals until someone sets campaign-specific goals.

## Funnel stages and volume

- Smart bidding wants volume. Treat **about 15 conversions in 30 days** per action as the floor for conversion-based bidding (value-based bidding does better with more). People often quote **40–50 a week**: that is Meta's ad-set learning threshold, not Google's. Say which platform a number belongs to.
- **Learning:** Google's learning period after a bid strategy or goal change is about a week, or a few conversion cycles. Low-volume accounts take longer to settle (weeks). Don't judge a change until learning has ended and the conversion lag has passed.
- A high-value but rare outcome (a sale, a paid membership) may never reach the floor on its own. The usual fix is to bid on a higher-volume earlier stage as well (a booking or a completed consult), either as another primary action or in the same custom goal.
- **Move down the funnel as volume grows.** Start bidding on the deepest stage that already has enough volume, track the deeper stages from day one (even at low volume, to measure stage-to-outcome rates), and switch bidding to them when they qualify.
- **When the client can't or won't send outcomes back** (legal limits, no CRM), bid on the deepest step you can observe, such as contact details submitted at the end of a booking flow, as one unweighted primary action.
- Bidding on two stages counts a person who reaches both twice. That is fine only when each stage carries a **value** that reflects its worth (purchase value times the chance the stage leads to a purchase). Without values, value-based bidding treats a free consult like a sale.
- A completed consult is a better signal than a booking when no-shows are common.
- **Never launch on Maximize clicks** to "gather data". It attracts low-quality and bot traffic and delays the first real leads. Start on the lead or booking action; if a new campaign stalls with no history, say so and treat any bridge as temporary.

## Values

- A value only steers bidding in value-based strategies (Target ROAS, Maximize conversion value). Elsewhere it is reporting.
- A **static value set on the action overrides** whatever the tag or upload sends. Check `value_settings.default_value` and `always_use_default_value` before trusting reported values.
- Offline uploads can send a fixed value or a property value. Free appointments sending their $0 total look like zero-value conversions to Google.
- To derive a stage value: (average outcome value) × (rate that stage leads to the outcome). Keep the inputs and formula written down with the value, so it can be updated when close rates change.
- **Values belong on business stages, not engagement.** Scoring schemes that give points to clicks, page views or partial form steps ($5 / $25 / $100 "qualified visit" values, or one blended 0–100 "quality" event) consistently do worse than raw funnel events, and they hide changes in lead quality. Under Maximize conversions or Target CPA values are ignored, so every micro-conversion counts as a full conversion; under value-based bidding arbitrary values steer bids toward whatever was scored highest.
- **One action with one fixed value doesn't need value-based bidding.** Use Maximize conversions (or Target CPA) instead of Maximize conversion value.
- Send a conversion's quality when you send the conversion. Google supports later adjustments (retractions and restatements), but a consistent upload delay that only sends qualified outcomes is simpler and cleaner than sending everything at once and correcting it afterwards.

## Changing goals safely

- Changing which actions are primary, or moving an action's category, changes what live campaigns optimize toward and resets learning.
- Typical sequence: create new actions and let them collect data first; move existing actions later, in a low-traffic window; put the new goal in a new campaign or a Google Ads **experiment** rather than switching a live campaign; loosen bidding targets (for example Maximize conversion value instead of a strict Target ROAS) while the campaign relearns.
- Make related changes in one batch, then leave them alone through learning instead of adjusting every few days.
- **Write the measurement plan before switching:** a baseline period (spend, clicks, CPC, the old and new actions), an early red-flag check, a proper read date after learning plus the conversion lag, and a rollback trigger (for example clicks or leads halving two weeks running).
- **Check each campaign's own goal setting.** Campaigns created by tools or provisioning code often have no campaign-specific goal and silently bid on the account default, which may be a different action than intended.
- Removed actions can still receive hits from old tags or uploads and record nothing; secondary actions still record uploads. Inventory tags and upload code against live action IDs when cleaning up.
