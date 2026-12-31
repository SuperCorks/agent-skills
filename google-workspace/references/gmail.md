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

Send only after the user has seen the final text and said to send it. Write the text in the command so the email guard can check it.

```bash
# Reply to everyone in a thread. Use +reply for the sender only, or +send for a new email.
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs run --account sim -- \
  gmail +reply-all --message-id <MESSAGE_ID> --cc bo@example.com,cy@example.com --body "$(cat <<'EOF'
Hi Ann,

Here is the link.
EOF
)"
```

On a reply to all, put everyone who should be in Cc in `--cc`, even people already on the thread. `gws` 0.22.5 only reads a header spelled `Cc`. Outlook writes `CC`, so those people are silently left off. Repeated addresses are removed. `--dry-run` doesn't show the recipients, so read the sent message back and check them.

Add `--draft` to save it as a draft instead. The guard refuses a raw `messages send` call, a saved draft's ID or a script, because they hide the text.

⚠️ Sending mail on behalf of the user requires explicit user permission per request.
