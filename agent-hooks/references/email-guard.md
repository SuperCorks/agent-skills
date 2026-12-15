# Email guard

## What the user reviews

Present one standalone assistant response in this exact format. Use a fenced text block so mail content displays literally. This example is a new message with no existing thread or draft link. For replies or saved drafts, present the draft with its thread link and leave sending to the user.

````markdown
Final email for review (new message, no draft link)
```text
Via: Gmail
From: sender@example.invalid
To: one@example.invalid
Cc: two@example.invalid
Bcc: three@example.invalid
Attachments: (none)
Subject: Private subject

Private body
Second line
```
````

The next human message must independently authorize that exact send. For this synthetic example, a valid instruction is “Yes, send this email to one@example.invalid, two@example.invalid, three@example.invalid.” The hook accepts “Send this email to” with an optional “Yes, ” or “Please ” prefix, optional “exact ” or “final ” before “email”, and an optional final period or exclamation mark. It requires all addresses, in To, Cc, Bcc order, separated by comma and space. Extra requests, quotes, names alone, omitted recipients and generic confirmations fail. Never supply the confirmation on the user's behalf.

- Use bare email addresses. List every recipient in the correct header and use `(none)` for empty Cc, Bcc and attachments. A sender and at least one To address are required.
- Use `Via: Gmail` for a supported direct Gmail tool, `Via: gws` for a literal helper call or `Via: gswitch demo` for profile `demo`. The local comparison includes the route. It cannot verify the authenticated account behind a tool.
- For each attachment show its absolute path followed by ` (SHA-256 <64 lowercase hex digits>)`. Put the first on the Attachments line and each additional entry on its own line. Compute digests locally before review. The hook rehashes regular files before and after Jev. It rejects final-component symlinks, more than 20 files or any file above 25 MiB.
- The exact subject, body, newlines and attachment list must match. HTML, additional MIME parts, invisible control characters, nested fences and automatic reply quoting are unsupported. An edited version needs a fresh review and a new send instruction.
- Review and confirmation must be less than ten minutes old in the active session. The reader checks up to 100 records from the last MiB. It accepts metadata, reasoning markers and the current tool call, and rejects intervening actions, other conversational turns or ambiguous records. Send must be the first action following authorization. A host that injects messages or delays transcript updates can cause denials.

## What can pass

| Proposed action | Behavior |
| --- | --- |
| Gmail reads, draft creation and updates, literal helper `--draft` or `--dry-run` | Abstain. Normal permissions apply. |
| “Looks good” or “let’s send the Google Docs with public sharing” after a revision | Deny sending. |
| Direct `mcp__codex_apps__gmail_send_email`, `mcp__gmail__send_email`, `mcp_gmail_send_email` or `gmail_send_email` | Eligible only with the exact inline schema below and full evidence. |
| Single literal `gws gmail +send`, optionally prefixed with `gswitch run <profile> --` | Eligible with explicit `--from`, `--to`, `--subject`, `--body`, optional `--cc`, `--bcc`, `-a` or `--attach`. Use plain POSIX literals. |
| Stored draft ID, raw API send, automatic reply or forward, detected script or nested code send | Deny. The final message cannot be bound to the call. |
| Ambiguous command without a recognized send | Ask Jev when relevant context is available. A valid score below 0.90 leaves normal permissions in place. |
| Recognized send with missing evidence, malformed input, Jev error or timeout, used confirmation, inaccessible state | Deny. Keep the draft unsent. |

The direct schema has string fields `from_address`, `to`, `subject`, optional string fields `cc` and `bcc`, optional `attachment_files` as a list of paths, and `payload` shaped like `{"mime_type":"text/plain","body":{"content":"…"}}`. Unknown fields deny. The Gmail connector's `send_draft` only supplies a mutable draft ID. The hook neither reads a mailbox nor assumes an earlier draft snapshot is still current.

## Evidence and privacy

The guard uses two separate [Jev Noul questions](https://docs.typesafe.ai/primitives/noul) through the [System One API](https://docs.typesafe.ai/api/system-one). Each invocation asks at most one question. Neither threshold has been calibrated on real mail.

**Is this command sending email?** Known sends skip this question. For ambiguous scripts and commands, the guard looks for mail or delivery clues in the operation and nearby conversation. It extracts ordered labels locally, such as `script`, `notify`, `read` and `tasks`. Jev gets the operation labels, whether inspection was incomplete and up to three recent messages represented by role and labels only. The reader looks back ten minutes at most, stopping at the previous user turn. It excludes tool results and thinking. An earlier discussion of email alone should never identify a task read as a send.

A valid probability of 0.90 or higher blocks the likely send because the exact email cannot be verified. Lower scores, including uncertainty, leave normal permissions in place. A missing script alone is insufficient to block. An uninspectable operation with both mail and send clues still blocks locally. Missing context blocks suspicious mail actions or opaque mail scripts. If Jev fails, a command with mail clues or a delivery action in a mail conversation blocks. A service failure alone leaves unrelated commands alone.

**Did the user authorize this exact send?** For a supported send, the shared policy compares the locally reconstructed review with the transcript and checks the latest human wording. Only a match reaches this second question. Jev must return a valid affirmative probability of at least 0.99. A service failure, including missing credits, denies the send.

The request describes a Gmail send, pseudonymous recipient positions such as TO1, CC1 and BCC1, attachment count, the fact that the operation matches the review, a fixed summary of what the assistant showed, and only the recognized send phrase with addresses replaced. No raw email, paths, file hashes, account names, command strings, arbitrary user text, IDs or history go in the request. The API key goes only in the HTTPS Authorization header. The hook writes no logs. Hosts may independently retain commands and transcripts.

After rechecking the transcript and files, the worker atomically creates an empty marker named by the hash of the host and confirmation ID in `~/.agent-hooks/email-guard/`. Directory mode must be private. A concurrent attempt loses the exclusive create. A later host prompt, failure or cancellation can consume approval without sending. Review again for a retry. Do not delete markers while confirmations are current.

## Coverage limits

For Claude in T3, the guard trusts the local SDK prompt metadata and T3's forwarding header. It checks the entire message and never extracts approval from quoted or prefixed text. An automated message with identical metadata and no forwarding header could look like a human prompt. The guard does not query T3's database.

This is a best-effort interception point. It cannot prove that the user read the screen, establish human identity independently of host provenance, or prevent tampering with same-user files, executables, hooks or transcripts. A shell alias, tool rewrite, server-side change or file swap after checking can change what actually happens. Keep Gmail permissions and ordinary host checks in place.

The guard scans code for direct sends. It applies shell parsing to shell input, recognizable command lines and literal command arguments such as `exec_command({cmd: "python3 task.py"})`. This keeps apostrophes in unrelated JavaScript from breaking shell parsing. It does not evaluate JavaScript or resolve dynamically constructed commands.

For a script created and run in one shell call, the guard tracks literal `cat` here-documents in memory. It resolves `$PWD`, simple path assignments such as `S=/tmp/example`, and literal directory changes in order. It checks the new contents and local Python imports before execution, even if an older file exists. This inspection never evaluates shell expressions or reads variable values from the environment. Use quoted here-document delimiters for literal source. Unresolved paths, appends and bodies requiring shell expansion mark inspection incomplete. An opaque script with no visible mail clues can slip through. The classifier can also miss intent when labels lose context.

Static detection inspects local script files, including ordinary Python imports and package initializers. It never executes inspected files. The scan is bounded to 40 files of at most 512 KiB each. Dynamic imports, installed packages, generated code, indirect commands, aliases, alternate interpreters, background tasks, encoded data and opaque wrappers may escape detection. Examples in code and unreadable scripts can cause false positives. UI clicks, hosted tools, delegated work and other processes may never reach this hook. Use the host-specific verification procedure before relying on coverage.
