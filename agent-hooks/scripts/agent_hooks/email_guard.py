"""Bind a visible review to a single supported email operation."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re
import unicodedata

from .hosts import require


def visible(text, multiline=False):
    require(isinstance(text, str) and text.strip())
    require(all((multiline and c == "\n") or not unicodedata.category(c).startswith("C")
                for c in text))
    require(chr(96) * 3 not in text)
    return text


def addresses(value):
    if value == "":
        return ()
    items = tuple(item.strip(" ") for item in value.split(","))
    for address in items:
        require(re.fullmatch(r"[a-zA-Z0-9._+-]+@[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+", address))
    return items


def attachment(filename):
    path = Path(visible(filename))
    require(path.is_absolute() and path.is_file() and not path.is_symlink())
    require(path.stat().st_size <= 25 * 1024**2)
    with path.open("rb") as stream:
        digest = sha256()
        while chunk := stream.read(65536):
            digest.update(chunk)
    return f"{filename} (SHA-256 {digest.hexdigest()})"


@dataclass(frozen=True)
class Email:
    route: str
    sender: str
    to: tuple
    cc: tuple
    bcc: tuple
    subject: str
    body: str
    files: tuple

    def review(self):
        fence = chr(96) * 3
        files = "\n".join(self.files) or "(none)"
        return (
            f"Final email for review (new message, no draft link)\n{fence}text\nVia: {self.route}\nFrom: {self.sender}\n"
            f"To: {', '.join(self.to)}\nCc: {', '.join(self.cc) or '(none)'}\n"
            f"Bcc: {', '.join(self.bcc) or '(none)'}\nAttachments: {files}\n"
            f"Subject: {self.subject}\n\n{self.body}\n{fence}"
        )

    def evidence(self, text):
        groups = (self.to, self.cc, self.bcc)
        recipients = ", ".join(self.to + self.cc + self.bcc)
        # Only closed-vocabulary fragments and locally generated labels leave the machine.
        match = re.fullmatch(
            r"(?i:(yes, |please )?(send this (?:exact |final )?email to ))"
            + re.escape(recipients) + r"([.!]?)", text)
        require(match)
        labels = [[f"{role}{i+1}" for i in range(len(group))]
                  for role, group in zip(("TO", "CC", "BCC"), groups)]
        human = (match[1] or "") + match[2] + ", ".join(sum(labels, [])) + match[3]
        return {
            "operation": {"action": "send email now", "channel": "Gmail",
                          "to": labels[0], "cc": labels[1], "bcc": labels[2],
                          "attachments": len(self.files), "exact_match_to_review": True},
            "messages": [
                {"role": "assistant", "text": "Final email for review (new message, no draft link)",
                 "shown": "sender, recipients, subject, full body and attachments of this operation"},
                {"role": "user", "text": human},
            ],
        }


def email(route, args):
    require(set(args) <= {"from_address", "to", "cc", "bcc", "subject", "payload", "attachment_files"})
    sender, = addresses(args["from_address"])
    to = addresses(args["to"])
    require(to)
    payload = args["payload"]
    require(set(payload) == {"mime_type", "body"} and payload["mime_type"] == "text/plain")
    require(set(payload["body"]) == {"content"})
    files = args.get("attachment_files", [])
    require(isinstance(files, list) and len(files) <= 20)
    return Email(route, sender, to, addresses(args.get("cc", "")), addresses(args.get("bcc", "")),
                 visible(args["subject"]), visible(payload["body"]["content"], multiline=True),
                 tuple(attachment(f) for f in files))
