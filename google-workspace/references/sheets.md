## Sheets recipes

```bash
# Read a range
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs run --account sim -- \
  sheets spreadsheets values get --params '{"spreadsheetId":"<SHEET_ID>","range":"Sheet1!A1:D"}'

# Write/append
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs run --account sim -- \
  sheets spreadsheets values append \
  --params '{"spreadsheetId":"<SHEET_ID>","range":"Sheet1!A:D","valueInputOption":"USER_ENTERED"}' \
  --json '{"values":[["Alice",30,"a@x.com","2026-05-01"]]}'
```
