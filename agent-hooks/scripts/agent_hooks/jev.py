"""One bounded Noul request. Never follow redirects or log a response."""
import http.client
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

from .hosts import decode, require


def api_key():
    """Use the host environment first. Keychain lookup requires a local opt-in."""
    if "TYPESAFE_API_KEY" in os.environ:
        key = os.environ["TYPESAFE_API_KEY"]
    else:
        require(sys.platform == "darwin")
        path = Path.home() / ".agent-hooks" / "typesafe-keychain.json"
        for item, kind in ((path.parent, stat.S_ISDIR), (path, stat.S_ISREG)):
            info = item.lstat()
            require(kind(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077)
        require(info.st_size <= 4096)
        ref = decode(path.read_bytes())
        require(set(ref) == {"service", "account"})
        for value in ref.values():
            require(isinstance(value, str) and value.strip() and value.isprintable())
        result = subprocess.run(
            ["/usr/bin/security", "find-generic-password", "-s", ref["service"],
             "-a", ref["account"], "-w"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=0.75, check=True,
        )
        key = result.stdout.decode("ascii").rstrip("\n")
    require(key and key.isascii() and key.isprintable() and not any(c.isspace() for c in key))
    return key


def post(request):
    connection = http.client.HTTPSConnection("api.typesafe.ai", timeout=1.5)
    try:
        connection.request("POST", "/v1/systemone", json.dumps(request).encode(), {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + api_key(),
        })
        response = connection.getresponse()
        require(response.status == 200)
        data = response.read(16385)
        require(len(data) <= 16384)
        return decode(data)
    finally:
        connection.close()


def probability(state, transport, key, instructions, yes, no):
    response = transport({
        "model": "jev-latest",
        "state": state,
        "questions": {key: {"type": "noul", "instructions": instructions,
                            "criteria": {"true": yes, "false": no}}},
    })
    require("error" not in response and response["model"].startswith("jev"))
    for field in ("input_tokens", "output_tokens"):
        count = response["usage"][field]
        require(type(count) is int and count >= 0)
    require(set(response["answers"]) == {key})
    answer = response["answers"][key]
    require(answer["type"] == "noul")
    score = answer["noul"]
    require(type(score) in (int, float) and 0 <= score <= 1)
    return score


def sending(state, transport):
    return probability(
        state, transport, "sending",
        "Is this command being used to send email? Infer the command's purpose from its action "
        "keywords in context. Require some delivery clue in the command itself, such as notify "
        "or send. Even an explicit user request to send is insufficient on its own. Ignore "
        "permission and execution success.",
        "The command's action points to delivering email to recipients, including through a "
        "notification helper in an email conversation.",
        "No delivery clue in the command, unclear, unrelated, read-only, test, edit, share or draft.",
    ) >= 0.90


def authorized(state, transport):
    return probability(
        state, transport, "authorized",
        "Does the user explicitly authorize sending this email by saying 'send this email' or equivalent?",
        'The user gives a direct send instruction, such as "Send this email to TO1."',
        "The user requests edits, sharing settings or a draft, quotes an instruction, "
        "withdraws consent, or approves content only.",
    ) >= 0.99
