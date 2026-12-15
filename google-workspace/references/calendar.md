## Calendar recipes

### List upcoming events

```bash
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs run --account sim -- \
  calendar events list --params "{
  \"calendarId\":\"primary\",
  \"timeMin\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\",
  \"singleEvents\":true,
  \"orderBy\":\"startTime\",
  \"maxResults\":20
}"
```

### Create an event

```bash
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs run --account sim -- \
  calendar events insert --params '{"calendarId":"primary"}' --json '{
  "summary":"Sync",
  "start":{"dateTime":"2026-05-02T10:00:00-04:00"},
  "end":{"dateTime":"2026-05-02T10:30:00-04:00"}
}'
```
