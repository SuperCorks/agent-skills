"""Small, non-executing subset of shell path expansion and here-documents."""
from pathlib import Path
import re
import shlex

from .hosts import decode, require


VARIABLE = re.compile(r"\$(?:\{(\w+)\}|([a-zA-Z_]\w*))")
ASSIGNMENT = re.compile(r"([a-zA-Z_]\w*)=(.*)", re.S)
SEPARATORS = {";", "&&", "||", "|", "&", "(", ")"}
LITERAL_DOLLAR = "\x01"
DOCUMENT = "\x02"

DRIVE_PARAMS = re.compile(
    r"""(?<![\w.-])gws[ \t]+drive[ \t]+permissions[ \t]+create[ \t]+(?:\\\n[ \t]*)?"""
    r"""--params(?:[ \t]+|=)(?P<arg>'[^']*'|"(?:[^"\\]|\\.)*")(?=$|[\s;&|<>])"""
)


def drive_evidence(command):
    """Hide only a disabled notification key from both raw and token scans."""
    key = "sendNotificationEmail"
    if key not in command:
        return command

    def project(match):
        try:
            # Parse the quoted JSON without expanding file IDs or executing shell code.
            raw, = shlex.split(match["arg"])
            params = decode(raw)
        except (ValueError, RecursionError):
            return match[0]
        if (isinstance(params, dict) and params.get(key) is False and raw.count(key) == 1
                and re.search(r'"sendNotificationEmail"\s*:', raw)):
            return match[0].replace(key, "disabled")
        return match[0]

    return DRIVE_PARAMS.sub(project, command)


def expand(text, root, variables):
    """Only substitute known literals. Never consult the process environment."""
    size = len(text)

    def replace(match):
        nonlocal size
        name = match[1] or match[2]
        value = str(root) if name == "PWD" else variables.get(name, match[0])
        size += len(value) - len(match[0])
        require(size <= 1024 * 1024)
        return value

    return VARIABLE.sub(replace, text)


def path_for(word, root, variables):
    value = expand(word, root, variables)
    require(value and len(value) <= 4096 and not re.search(r"[$`*?\[\]{}\x01]", value))
    path = root / Path(value).expanduser()
    require(path.is_absolute())
    return path


def assignment(tokens, i, root, variables):
    match = ASSIGNMENT.fullmatch(tokens[i])
    if not match:
        return False
    name, value = match.groups()
    value = expand(value, root, variables)
    variables.pop(name, None)
    # A prefix assignment on a command does not update the caller's shell.
    if i + 1 == len(tokens) or tokens[i + 1] in (";", "&&"):
        if re.fullmatch(r"[\w./+@%-]{1,4096}", value):
            variables[name] = value
    return True


# Restrict generated files to literal cat redirections. Bare delimiters are
# safe only when the body has no shell expansions or line continuations.
TARGET = r"""(?:"[^"\n]+"|'[^'\n]+'|[^\s;|&<>]+)"""
HEADER = re.compile(
    rf"""(?:^|(?<=;))[ \t]*(?:cat[ \t]*(?:(?P<op>[>]{{1,2}})[ \t]*(?P<before>{TARGET})[ \t]*)?"""
    rf"""|(?P<python>python[\d.]*[ \t]+-)[ \t]*)"""
    rf"""<<[ \t]*(?P<quote>['"]?)(?P<end>\w+)(?P=quote)"""
    rf"""(?:[ \t]*(?P<after_op>[>]{{1,2}})[ \t]*(?P<after>{TARGET}))?[ \t]*$"""
)


def documents(command):
    """Replace each supported document with a token at its original position."""
    require(DOCUMENT not in command and LITERAL_DOLLAR not in command)
    docs = {}
    if "<<" not in command:
        return command, docs
    lines = iter(command.split("\n"))
    result = []
    for line in lines:
        header = HEADER.search(line) if "<<" in line else None
        if not header:
            result.append(line)
            continue
        target = header["before"] or header["after"]
        if bool(target) == bool(header["python"]):
            result.append(line)
            continue
        require(not (header["before"] and header["after"]))
        body = []
        for part in lines:
            if part == header["end"]:
                break
            body.append(part)
        else:
            raise ValueError("unterminated here-document")
        source = "\n".join(body) + "\n"
        if (header["op"] or header["after_op"]) == ">>" or (
            not header["quote"] and re.search(r"[$`\\]", source)
        ):
            source = None
        marker = DOCUMENT + str(len(docs))
        docs[marker] = (target, source)
        result.append(line[:header.start()] + marker)
    return "\n".join(result), docs


def tokenize(command):
    command, docs = documents(command)
    # shlex removes quotes. Protect dollars the current shell would not expand.
    command = re.sub(r"""'[^']*'|"(?:[^"\\]|\\.)*"|\\.""",
                     lambda m: m[0].replace("$", LITERAL_DOLLAR) if m[0][0] == "'"
                     else m[0].replace("\\$", LITERAL_DOLLAR), command, flags=re.S)
    lexer = shlex.shlex(command.replace("\\\n", ""), posix=True, punctuation_chars=";&|()\n>")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    tokens = [";" if re.fullmatch(r"[;&|()\n]*\n[;&|()\n]*", token) else token for token in lexer]
    return tokens, docs
