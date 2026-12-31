"""Small, non-executing subset of shell parsing, expansion and here-documents."""
from pathlib import Path
import re
import shlex

from .hosts import require


VARIABLE = re.compile(r"\$(?:\{(\w+)\}|([a-zA-Z_]\w*))")
ASSIGNMENT = re.compile(r"([a-zA-Z_]\w*)=(.*)", re.S)
SEPARATOR = re.compile(r"[;&|()\n]+")
# Private stand-ins for text the current shell would not expand.
LITERAL_DOLLAR = "\x01"
DOCUMENT = "\x02"
TEXT = "\x03"
LITERAL_TICK = "\x04"
STAND_INS = LITERAL_DOLLAR + DOCUMENT + TEXT + LITERAL_TICK

ANSI = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", "'": "'", '"': '"'}
QUOTED = re.compile(r"""(?:(?<=\s)|^)\#[^\n]*|\$'((?:[^'\\]|\\.)*)'|'[^']*'|"(?:[^"\\]|\\.)*"|\\.""", re.S | re.M)
# "$(cat <<'EOF' ... EOF)" is how agents usually pass a multi-line body.
CAT_DOCUMENT = re.compile(
    r"""\$\(\s*cat\s*<<-?[ \t]*(['"]?)(\w+)\1[ \t]*\n(.*?)(?:(?<=\n)|\n)[ \t]*\2[ \t]*\n?\s*\)""", re.S)
CAT_FILE = re.compile(r"""\$\((?:\s*cat\s+|\s*<\s*)(?:'([^'\n]+)'|"([^"\n]+)"|([^\s'"()]+))\s*\)""")


def is_separator(token):
    return bool(SEPARATOR.fullmatch(token))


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
    require(value and len(value) <= 4096 and not re.search(rf"[$`*?\[\]{{}}{STAND_INS}]", value))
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
    if i + 1 == len(tokens):
        variables[name] = value
    return True


def literal(word, root, variables, texts, read):
    """The exact text a word expands to, or None when only the shell can tell.

    `texts` holds here-document strings and one-item tuples naming a file, which
    `read` turns into text.
    """
    value = expand(word, root, variables)
    if "$" in value or "`" in value:
        return None

    def text(match):
        item = texts[int(match[1])]
        return item if isinstance(item, str) else read(path_for(item[0], root, variables)).rstrip("\n")

    value = value.replace(LITERAL_DOLLAR, "$").replace(LITERAL_TICK, "`")
    try:
        return re.sub(f"{TEXT}(\\d+){TEXT}", text, value)
    except (OSError, ValueError, RuntimeError):
        return None


TARGET = re.compile(r"""(?P<op>>{1,2})[ \t]*(?P<path>"[^"\n]+"|'[^'\n]+'|[^\s;|&<>]+)""")
OPENING = re.compile(r"""(?<!<)<<(?!<)-?[ \t]*(?P<quote>['"]?)(?P<end>\w+)(?P=quote)""")
PYTHON_INPUT = re.compile(r"(?:^|\s)(?:\S*/)?python[\d.]*(?:\s+-[a-zA-Z]+)*(?:\s+-(?:\s.*)?)?$")
SHELL_INPUT = re.compile(r"(?:^|\s)(?:\S*/)?(?:bash|zsh|sh|ssh)\s*(?:\s[^;&|]*)?$")


def documents(command):
    """Replace each here-document that becomes a program or file with a marker.

    `docs` maps a marker to its target file (None for Python's stdin) and text.
    Input for any other program is data and is dropped.
    """
    docs = {}
    lines = command.split("\n")
    result = []
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        opening = OPENING.search(line)
        end = opening and next(
            (n for n in range(i, len(lines)) if lines[n].strip("\t ") == opening["end"]), None)
        if not end:
            result.append(line)
            continue
        body, i = lines[i:end], end + 1
        before, after = line[:opening.start()], line[opening.end():]
        segment = re.split(r"[;&|(]|\b(?:do|then|else)\b", before)[-1]
        target = TARGET.search(segment) or TARGET.match(after.lstrip())
        source = "\n".join(body) + "\n"
        if not opening["quote"] and re.search(r"[$`\\]", source):
            source = None
        marker = f" {DOCUMENT}{len(docs)} "
        head = before[:len(before) - len(segment)]
        if PYTHON_INPUT.search(TARGET.sub("", segment).rstrip()):
            docs[marker.strip()] = (None, source)
            result.append(head + marker + after)
        elif re.match(r"\s*cat\b", segment) and target:
            docs[marker.strip()] = (target["path"], None if target["op"] == ">>" else source)
            result.append(head + marker + TARGET.sub("", after, count=1))
        elif SHELL_INPUT.search(segment):
            result += [before + after, *body]
        else:
            result.append(before + after)
    return "\n".join(result), docs


def tokenize(command):
    """Return words, here-documents keyed by marker, and text set aside by index."""
    require(not any(c in command for c in STAND_INS))
    texts = []

    def keep(text):
        texts.append(text)
        return f"{TEXT}{len(texts) - 1}{TEXT}"

    def document(match):
        if not match[1] and re.search(r"[$`\\]", match[3]):
            return match[0]
        return keep(match[3].rstrip("\n"))

    def quoted(match):
        text = match[0]
        if text[0] == "#":
            return ""
        if text.startswith("$'"):
            return keep(re.sub(r"\\(.)", lambda m: ANSI.get(m[1], m[0]), match[1], flags=re.S))
        if text[0] == "'":
            return text.replace("$", LITERAL_DOLLAR).replace("`", LITERAL_TICK)
        return text.replace("\\$", LITERAL_DOLLAR).replace("\\`", LITERAL_TICK)

    command = CAT_DOCUMENT.sub(document, command)
    command = CAT_FILE.sub(lambda m: keep((m[1] or m[2] or m[3],)), command)
    command, docs = documents(command)
    command = QUOTED.sub(quoted, command)
    lexer = shlex.shlex(command.replace("\\\n", ""), posix=True, punctuation_chars=";&|()\n>")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    return list(lexer), docs, texts
