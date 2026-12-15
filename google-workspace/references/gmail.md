## Gmail recipes

### List recent messages

```bash
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs run --account sim -- \
  gmail users messages list --params '{"userId":"me","q":"in:inbox newer_than:7d","maxResults":20}'
```

### Get a message body

```bash
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs run --account sim -- \
  gmail users messages get --params '{"userId":"me","id":"<MESSAGE_ID>","format":"full"}'
```

### Send a message

```bash
# Build a base64url-encoded RFC 822 message
RAW=$(printf 'To: a@b.com\r\nSubject: hi\r\n\r\nbody' | base64 | tr -d '=' | tr '/+' '_-' | tr -d '\n')
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs run --account sim -- \
  gmail users messages send --params '{"userId":"me"}' --json "{\"raw\":\"$RAW\"}"
```

⚠️ Sending mail on behalf of the user requires explicit user permission per request.
