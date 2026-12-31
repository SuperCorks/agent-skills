"""Decide whether the user's own words tell the agent to send an email."""
import re


# Lead-ins that don't change what the rest of the clause says.
LEAD_IN = re.compile(
    r"^(?:yes|yep|yeah|yup|ok|okay|sure|alright|perfect|great|good|nice|cool|lgtm|thanks|thank you|approved|confirmed"
    r"|please|pls|now|then|and|so|just|also|(?:it |that |this )?looks (?:good|great|fine)|all good|go ahead|go|do it"
    r"|feel free|let'?s|you can|you may|you should|can you|could you"
    r"|i (?:hereby |fully )?(?:approve|authori[sz]e|confirm)(?: of)?(?: you(?:r)?)?"
    r"|i(?:'m| am) (?:ok|okay|fine|good) with you|i(?:'d like| would like| want| need) you)(?=\s|$)\s*(?:to\s+)?", re.I)
WHAT = r"(?:it|them|this|that|these|those|both|all|everything|each|one|two|three|him|her|#?[a-z]?\d+)"
NEXT = (r"(?:\s*$|\s+(?:to|now|as|from|via|with|without|right|away|off|out|asap|please|for|since|because|so|and|or|but|"
        r"immediately|today|tonight|tomorrow|again|in|on|at|too|then|when|once|of)\b)")
MESSAGE = r"(?:e-?mails?|drafts?|mails?|repl(?:y|ies)|responses?|messages?|notes?|follow-?ups?|ones?|versions?)"
SEND = re.compile(
    rf"^(?:re)?(?:send|sending|forward|forwarding)(?:"
    rf"\s+{WHAT}(?:\s*(?:,|and|&|\+)\s*{WHAT})*(?:\s+all)?{NEXT}"
    rf"|(?!\s+(?:me|us|an?|another|some)\b)(?:\s+[\w'.-]+){{0,4}}?\s+{MESSAGE}\b"
    rf"|\s+(?:now|away|off|out|asap|immediately|to|as|from|via|please|again)\b"
    rf"|\s*$)", re.I)
# "once I approve" keeps the decision open.
DEFERRED = re.compile(r"\b(?:once|after|when|until|unless|if) (?:i|i've|we)\b", re.I)
WITHDRAWN = re.compile(
    r"^(?:no\s+|oh\s+|oops\s+)?(?:wait|stop|hold(?: on| off)?|cancel|never ?mind|nvm|actually|instead|not yet"
    r"|(?:don't|do not) (?:re)?(?:send|forward|do (?:it|that))(?: (?:it|them|this|that|anything|any|the .*))?(?: yet)?$)",
    re.I)
SHORT_YES = re.compile(
    r"^(?:yes|yep|yeah|yup|y|ok|okay|sure|go|go ahead|do it|approved?|confirmed?)"
    r"(?:[\s,]+(?:please|go|go ahead|do it|do that|thanks|approved?|confirmed?|now))*$", re.I)
# The whole message has to ask for another try. "Try again with a shorter intro" is an edit.
RETRY = re.compile(
    r"^(?:(?:re-?try|try)(?: (?:it|that|this|sending(?: (?:it|that|this|the e-?mail))?|to send (?:it|that|this|the e-?mail)))?"
    r"(?: (?:again|once more|one more time|now))*|(?:give it )?(?:another|one more) (?:try|shot|go)|again)(?: please)?$", re.I)
OFFER = re.compile(r"\b(?:send|sending)\b[^.?!\n]*\?", re.I)


def clauses(text):
    """Yield (clause, ends_with_question_mark), leaving out quoted text."""
    text = text.strip().replace("\u2019", "'")
    # An answer typed in quotes, as in: Reply "send both".
    text = re.sub(r"""^["\u201c'`]([^"\u201d`\n]+)["\u201d'`][.!]?$""", r"\1", text)
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"(?m)^\s*>.*$", " ", text)
    text = re.sub(r"\"[^\"]*\"|\u201c[^\u201d]*\u201d|`[^`]*`", " [quote] ", text)
    for match in re.finditer(r"([^.,;:!?()\n\u2013\u2014]+)([.,;:!?()\n\u2013\u2014]?)", text[:4000]):
        clause = match[1].strip(" -*_")
        if clause:
            yield clause, match[2] == "?"


def withdraws(text):
    return any(WITHDRAWN.match(clause) for clause, _ in clauses(text))


def bare(clause):
    """The clause without its lead-ins, and whether it asks the agent to do something."""
    rest = clause
    while (shorter := LEAD_IN.sub("", rest)) != rest:
        rest = shorter
    return rest, bool(re.match(r"(?:please )?(?:can|could) you\b", clause, re.I))


def retries(text):
    """True when the message only asks to try the last thing again."""
    parts = [(*bare(clause), question) for clause, question in clauses(text)]
    parts = [part for part in parts if part[0]]
    return bool(parts) and all(RETRY.match(rest) and rest.lower() != "try" and (request or not question)
                               for rest, request, question in parts)


def approves(text, offer=""):
    """True for an instruction to send. `offer` is what the user was replying to."""
    parts = list(clauses(text))
    if any(WITHDRAWN.match(clause) for clause, _ in parts):
        return False
    for clause, question in parts:
        rest, request = bare(clause)
        if SEND.match(rest) and not DEFERRED.search(clause) and (request or not question):
            return True
    # "Yes" only counts as the answer to a question about sending.
    question, _, answer = text.strip().rpartition("\n")
    return bool(SHORT_YES.match(answer.strip(" .!\t*_")) and OFFER.search(question or offer))
