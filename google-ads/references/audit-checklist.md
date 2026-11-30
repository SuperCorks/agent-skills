# Account audit checklist

Read-only. Record what you saw, the date range, and where you saw it.

## Conversions

- [ ] List every conversion action: category, primary/secondary, source, count setting, value setting (static value?), lookback windows, status. Note removed actions still receiving hits.
- [ ] For each goal: which campaigns use it (account default vs campaign-specific) and which primary actions it holds. Flag goals that mix services or funnel stages.
- [ ] Account-default goals still apply to new campaigns even when current campaigns use campaign-specific goals. Flag misconfigured or empty actions there (for example a GA4 import or offline action with no data).
- [ ] Custom goals: their actions and campaigns.
- [ ] Overlaps: two primary actions for the same outcome, a booking action whose trigger matches other services, an offline outcome primary next to the online step it follows.
- [ ] Diagnostics: tag status, enhanced conversions (including for leads), offline upload health and match rate, consent mode.
- [ ] Ratio of Google conversions to first-party outcomes with a click ID, month by month.

## Campaign settings

- [ ] Run the pre-launch check in [campaign-setup.md](campaign-setup.md) against each live Search campaign (campaign goal set, bid strategy, AI Max, match types, location option, shared negatives).
- [ ] Search terms: spend on generic, product-shopping or off-offer queries.
- [ ] Search Partners and Display expansion on Search campaigns: clicks and conversions vs real outcomes.
- [ ] Point-scored or engagement actions used as primary conversions.
- [ ] Brand exclusions on PMax, and brand ad groups inside non-brand campaigns.
- [ ] Auto-apply recommendations.
- [ ] Customer acquisition (new customer) settings and their audience requirements.
- [ ] Bid strategy and targets vs volume (about 15 conversions in 30 days); "Limited by budget"; budgets vs actual daily spend.
- [ ] Policy limits (health categories often restrict PMax and Demand Gen).
- [ ] Unknown, paused or removed campaigns that spent in the period.

## Tracking on the site

- [ ] Every tag and GTM container on the site, and who owns each (vendor containers, Shopify app pixels, server-side containers).
- [ ] Click IDs saved through to bookings/sales (latest Google click, all three ID types), including through script-delay plugins and cross-domain links.
- [ ] Consent mode behaviour for tags blocked on first load.
