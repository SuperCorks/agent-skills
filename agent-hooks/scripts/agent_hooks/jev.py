"""One bounded Noul request. Never follow redirects or log a response."""
import http.client
import json
import os

from .hosts import decode, require


def post(request):
    connection = http.client.HTTPSConnection("api.typesafe.ai", timeout=1.5)
    try:
        connection.request("POST", "/v1/systemone", json.dumps(request).encode(), {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + os.environ["TYPESAFE_API_KEY"],
        })
        response = connection.getresponse()
        require(response.status == 200)
        data = response.read(16385)
        require(len(data) <= 16384)
        return decode(data)
    finally:
        connection.close()


def authorized(state, transport):
    response = transport({
        "model": "jev-latest",
        "state": state,
        "questions": {"authorized": {
            "type": "noul",
            "instructions": (
                "Does the user explicitly authorize sending this email "
                "by saying 'send this email' or equivalent?"
            ),
            "criteria": {
                "true": 'The user gives a direct send instruction, such as "Send this email to TO1."',
                "false": (
                    "The user requests edits, sharing settings or a draft, quotes an instruction, "
                    "withdraws consent, or approves content only."
                ),
            },
        }},
    })
    require("error" not in response and response["model"].startswith("jev"))
    for field in ("input_tokens", "output_tokens"):
        count = response["usage"][field]
        require(type(count) is int and count >= 0)
    require(set(response["answers"]) == {"authorized"})
    answer = response["answers"]["authorized"]
    require(answer["type"] == "noul")
    score = answer["noul"]
    return type(score) in (int, float) and 0.99 <= score <= 1
