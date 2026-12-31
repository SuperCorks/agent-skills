# Email guard

The guard stops an email the user hasn't seen or hasn't told the agent to send. It ignores everything else.

## Send an approved email

1. Show the final email in a normal message: the recipients, the subject for a new email, the full text and any attachment names. For a reply to all, say so. No special format is needed.
2. Ask whether to send it.
3. When the user says to send it, run one command with the text written out.

```sh
gswitch run demo -- gws gmail +reply-all --message-id <id> --body 'Hi Ann,

Here is the link.'
```

Use `+reply` or `+reply-all` to answer in a thread, `+send` for a new email and `+forward` to forward one. On a reply to all, put everyone in Cc in `--cc`, even people already on the thread. `gws` 0.22.5 misses the original Cc list when the other mail program writes `CC`, as Outlook does. Repeated addresses are removed. For long text or text with quotes, use `--body "$(cat <<'EOF' … EOF)"` or `--body "$(cat body.txt)"`. A mail tool that takes the recipients, subject and full text also works.

After a denial, follow its message. If the user already said to send it and only the command was wrong, fix the command. That approval still counts, so don't ask again.

## What counts as approval

The user's latest message has to say to send it, in ordinary words: "send it", "send 1", "send both", "yes, send the email now", "I approve you sending it". "Yes" or "go ahead" counts when the agent had just asked whether to send. Answers on a question card and messages typed while the agent works count too. "Try again" keeps the approval right before it, if that email never went out.

These don't count: "looks good", an edit request, "send the Google Docs", "full send", a question, quoted text, or anything written by an agent or a tool. "Wait", "stop", "actually" or "don't send it" cancels an approval, even while the message is still queued.

## What gets checked

| Check | Refused when |
| --- | --- |
| Text | The user hasn't seen this exact wording. Line wrapping, Markdown, quote marks and curly quotes don't matter. |
| Version | The user saw a newer version after this one. |
| Subject | A new email's subject wasn't shown. |
| Recipients | An address wasn't shown with this email, or a reply to all wasn't described as one. |
| Cc | A `gws` reply to all doesn't have everyone shown in Cc in `--cc`, or another mail tool gets a Cc list that leaves someone out. Asking to drop someone turns this check off. |
| Attachments | A file is missing, wasn't named, or changed after the approval. |
| Repeats | The same email already went out after this approval. A failed attempt can be retried. |
| Readability | The final text isn't in the command: a saved draft's ID, a raw API call, a script, or a variable the guard can't resolve. |

A subagent can't send. It returns the draft to the main thread.

## What counts as a send

The guard looks at what a command runs, not at the words in it. It recognizes:

- `gws gmail` sends, replies and forwards, including through `gswitch`, `bash -c`, `ssh`, loops and other wrappers
- `sendmail`, `mail`, `msmtp` and similar programs, and `curl` calls to Gmail, SendGrid, Resend or an SMTP server
- Python and Node programs, inline or in a file, that call a mail API or launch one of the commands above. For Python this includes local imports, but only the functions the program uses.
- mail tools that send, reply or forward

Searching, reading, editing, testing or committing code that mentions email passes. So do drafts, `--dry-run` and `--help`. A program with a `send` option counts only when that option is used. If the guard can't read a command, it lets it through, because not knowing isn't evidence of a send.

## Privacy

Everything runs locally. The guard makes no network requests, writes no files and keeps no log. Denials are fixed sentences that never repeat the email, the command or the conversation.

## Limits

This prevents mistakes. It isn't a security boundary.

- It can't tell who a reply to all really reaches if the Cc addresses weren't shown. Show them, then read the sent message back and compare.
- It can't tell which account a command uses, or which thread a message ID belongs to. Check both before sending.
- It misses sends it can't see: browser clicks, hosted tools, installed packages, code that builds its commands while running, other languages, and an app that sends email as part of its own work.
- Sharing a Google Drive file can make Google email the recipient. That isn't treated as an email.
- In T3, it relies on local message metadata to tell the user from another agent. An automated prompt with identical metadata would look like the user.
- It reads the last 32 MiB of the conversation.
