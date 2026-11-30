# Getting Google Ads data

Pick the lightest route that answers the question. The client's route (profile, login, customer ID, API secrets) is in `accounts.local.md`.

## UI through BrowserSkill

- Use the client's Chrome profile (`web-computer-use` resolves it) and confirm the customer ID in the header before reading.
- Google often asks to "Verify it's you". Leave the page on the prompt and hand it to the user with `bsk request-help` and a completion check on `ads.google.com/aw/`; don't stop to ask in chat.
- Useful pages: `ads.google.com/aw/conversions` (Goals → Conversions → Summary) lists goals by category with their primary actions; expand a goal's panel to see its actions, optimization (Primary/Secondary), source, All conv. and value. The **Custom goals** section is at the bottom. Opening a custom goal shows the action picker; press **Cancel** to leave without saving.
- For read-only audits change only the date picker. Don't add columns or save views; note what the saved view doesn't show instead.
- In a background Agent Window, Google Ads can sit on its loading mask for minutes; retry or bring the window forward.
- Read numbers from the page's text (accessibility tree) rather than screenshots where possible; screenshot for the user.

## Scripts Preview (no API token)

When there is no developer token, a Google Ads Script can query the account in **Preview**:

1. Open an existing script in the account (Tools → Bulk actions → Scripts) and save its original code locally.
2. Paste read-only code: guard with `if (!AdsApp.getExecutionInfo().isPreview()) throw ...` and check the customer ID; use only `AdsApp.search('SELECT ...')`; no Sheets, email, URL fetches, or raw personal IDs.
3. Log one JSON record per line (`Logger.log(JSON.stringify(row))`) and end with a sentinel such as `{k:'done'}` so you know the log is complete.
4. Click **Preview** (never Run). The button may need Enter. Copy the log out and parse it locally.
5. Restore the original code: Preview saves the edited script.

## Google Ads API (REST)

- `POST https://googleads.googleapis.com/v{N}/customers/{customerId}/googleAds:search` with a GAQL `query`, paginate with `pageToken`. Check the current API version before use.
- Headers: `developer-token`, `Authorization: Bearer <token>`, and `login-customer-id` (the manager account, or the account itself without one).
- `customers:listAccessibleCustomers` checks access.
- Scope: `https://www.googleapis.com/auth/adwords`.

Useful GAQL:
- Campaigns: `campaign.id, campaign.name, campaign.advertising_channel_type, campaign.status, campaign.tracking_url_template, campaign.final_url_suffix`.
- Metrics: `metrics.cost_micros, clicks, impressions, conversions, all_conversions, conversions_value`, and the `*_by_conversion_date` variants; segment by `segments.date` and `segments.conversion_action_name`.
- Clicks: `click_view.gclid` (one day per query, ~90 days kept).
- Actions: `conversion_action.id, name, status, type, category, primary_for_goal, counting_type, value_settings.default_value, value_settings.always_use_default_value, click_through_lookback_window_days, attribution_model_settings.attribution_model`.

## BigQuery copies

Segment-synced or transfer `google_ads` tables are convenient but: cost is in micros, raw loads can duplicate rows (deduplicate by ID), and conversions can lag the live API when re-syncs stop. Pull conversions live when the numbers matter.

## Keyword Planner and Trends

- Accounts without active spend show volume **ranges only** (no monthly breakdown).
- Opening a plan auto-saves a draft plan in that account. Never create campaigns or touch billing in an account used only for research.
- The "Saved keywords stats" CSV is UTF-16 and tab-separated; ranges come as midpoints (500 = 100–1K). Close variants are merged into one row.
- Record location, language, network and date range with any numbers. Competition is advertiser competition, not SEO difficulty.
- Google Trends charts may not render in a background browser; calling `/trends/api/explore` then `/trends/api/widgetdata/multiline` from a trends.google.com page works. Quote multi-word terms (unquoted terms are broad match).
