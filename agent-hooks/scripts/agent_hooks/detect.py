"""Identify candidate operations without running commands, scripts or imports."""
import ast
from dataclasses import dataclass, field
from pathlib import Path
import re
import shlex

from .hosts import require
from .shell import LITERAL_DOLLAR, SEPARATORS, assignment, expand, path_for, tokenize


# These are detectors, never proof of authorization.
SEND = re.compile(
    r"(?:gmail|mail|email)[\w._/-]*?(?:send(?!ing_addresses)|forward|reply)"
    r"|(?:send|forward|reply)[\w._/-]*?(?:mail|draft)"
    r"|(?:drafts|messages)\s*(?:\(\s*\))?\s*[./\s]+send\b"
    r"|gmail\s+(?:\+send|\+reply(?:-all)?|\+forward)\b"
    r"|\b(?:sendmail|send_message|send_email|send_raw_email)\s*\("
    r"|(?:drafts|messages)\s*\(\s*\)[\s\S]{0,4096}?\.send\s*\("
    r"|['\"](?:drafts|messages)['\"]\s*,\s*['\"]send['\"]"
    r"|['\"]gmail['\"]\s*,\s*['\"]\+(?:send|reply|forward)"
    r"|\b(?:smtp(?:_ssl)?|smtplib|nodemailer)\b"
    r"|(?:^|[;&|\s/])(?:sendmail|mailx|msmtp)\s",
    re.I,
)
SHELL = {"bash", "shell", "shell_command", "exec_command", "run_command", "powershell",
         "functions.exec_command", "terminal", "run_shell_command"}
CODE = {"exec", "functions.exec", "js", "node_repl", "python", "execute_code", "write_stdin"}
INTERPRETER = re.compile(r"^(?:python(?:\d+(?:\.\d+)?)?|pypy3?|bash|sh|zsh|node|ruby|perl)$")
SCRIPT = re.compile(r"(?<![\w.])(?:[\w./~-]+)\.(?:py|[cm]?js|sh|zsh|rb|pl)\b")
# Literal shell arguments in tool objects and common process launchers.
COMMAND_START = re.compile(
    r"""(?:\b(?:cmd|command|CommandLine)["']?\s*:|\b(?:exec|execSync|system)\s*\()\s*(["'`])"""
)
COMMAND_BODY = {
    quote: re.compile(rf"""((?:[^\\{quote}]|\\.)*){quote}""", re.S)
    for quote in ("'", '"', "`")
}
ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\n": ""}


def imports(source):
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if base:
                yield base
            for alias in node.names:
                yield (base + "." + alias.name).lstrip(".")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr == "send" and re.search(r"gmail|drafts|messages", source, re.I):
                raise ValueError("indirect send")


@dataclass
class Scan:
    # None means a write whose contents cannot be determined. Never use the
    # disk copy for such paths, even if a previous invocation inspected it.
    writes: dict[Path, str | None] = field(default_factory=dict)
    seen: set[tuple] = field(default_factory=set)
    reads: int = 0

    def write(self, path, source):
        self.writes[path.resolve()] = source
        require(len(self.writes) <= 40)
        self.seen.clear()  # An imported helper may have changed.

    def exists(self, path):
        return path.is_file() or (bool(self.writes) and path.resolve() in self.writes)


def inspect_script(path, roots, scan, *, cwd=None, interpreter=""):
    path = path.expanduser().resolve()
    key = (path, cwd, interpreter)
    if key in scan.seen:
        return
    require(scan.reads < 40)
    scan.reads += 1
    scan.seen.add(key)
    if path in scan.writes:
        source = scan.writes[path]
        require(source is not None and len(source.encode()) <= 512 * 1024)
    else:
        require(path.is_file() and path.stat().st_size <= 512 * 1024)
        source = path.read_text(encoding="utf-8")
    require(not SEND.search(source))
    if interpreter in ("bash", "sh", "zsh") or path.suffix in (".sh", ".zsh"):
        # Starting a script doesn't change the caller's working directory.
        inspect_command(source, str(cwd or path.parent), scan)
        return
    if (not interpreter.startswith(("python", "pypy")) and path.suffix != ".py"
            and "python" not in source.partition("\n")[0]):
        return
    inspect_imports(source, {path.parent, *roots}, scan)


def inspect_imports(source, roots, scan):
    # Look for local modules, including package initializers. Never import the code.
    for module in imports(source):
        parts = module.split(".")
        for root in roots:
            for i in range(1, len(parts) + 1):
                target = root.joinpath(*parts[:i])
                for candidate in (target.with_suffix(".py"), target / "__init__.py"):
                    if scan.exists(candidate):
                        inspect_script(candidate, roots, scan)


def inspect_command(command, cwd, scan=None):
    require(isinstance(command, str) and command.strip())
    require(not SEND.search(command))
    if not (SCRIPT.search(command) or re.search(r"\b(?:gws|python[\d.]*|pypy3?|node|bash|zsh|sh)\b", command)):
        return
    root = Path(cwd).expanduser()
    tokens, docs = tokenize(command)
    scan = scan or Scan()
    variables = {}
    require(not SEND.search(" ".join(tokens)))
    start = 0
    consumed_until = 0
    for i, word in enumerate(tokens):
        if i < consumed_until:
            continue
        if word in SEPARATORS:
            start = i + 1
            continue
        if word in docs:
            target, source = docs[word]
            if target:
                require(not (target.startswith("'") and "$" in target))
                name, = shlex.split(target)
                scan.write(path_for(name, root, variables), source)
            else:
                require(source is not None)
                inspect_imports(source, {root}, scan)
            continue
        if i == start and assignment(tokens, i, root, variables):
            continue
        if i == start and word == "unset":
            for name in tokens[i + 1:]:
                if name in SEPARATORS:
                    break
                variables.pop(name, None)
        if word in (">", ">>") and i + 1 < len(tokens):
            if SCRIPT.search(expand(tokens[i + 1], root, variables)):
                scan.write(path_for(tokens[i + 1], root, variables), None)
        if i == start and word == "cd" and i + 1 < len(tokens):
            root = path_for(tokens[i + 1], root, variables)
        # Retain script inspection for other launchers that take -c or -lc.
        if word in ("-c", "-lc") and i + 1 < len(tokens) and SCRIPT.search(tokens[i + 1]):
            inspect_command(tokens[i + 1], str(root), scan)
        interpreter = Path(word).name
        if not INTERPRETER.fullmatch(interpreter):
            if i == start and word.startswith(("./", "/", "../", "$")) and SCRIPT.search(expand(word, root, variables)):
                inspect_script(path_for(word, root, variables), {root}, scan, cwd=root)
            continue
        if i > start and (tokens[start] in ("which", "type", "echo", "printf")
                          or tokens[start:start + 2] == ["command", "-v"]):
            continue
        for pos in range(i + 1, len(tokens)):
            arg = tokens[pos]
            if arg in SEPARATORS:
                break
            if interpreter in ("bash", "sh", "zsh"):
                if arg == "--":
                    if pos + 1 < len(tokens) and tokens[pos + 1] not in SEPARATORS:
                        path = path_for(tokens[pos + 1], root, variables)
                        inspect_script(path, {root, path.parent}, scan, cwd=root, interpreter=interpreter)
                        consumed_until = pos + 2
                    break
                # A grouped -c (e.g. zsh -lic) takes a command string. Parse
                # it once in its own shell context, sharing the file budget.
                if re.fullmatch(r"-[a-zA-Z]*c[a-zA-Z]*", arg):
                    require(pos + 1 < len(tokens))
                    nested = expand(tokens[pos + 1], root, variables).replace(LITERAL_DOLLAR, "$")
                    require(nested not in SEPARATORS and not nested.startswith("-"))
                    inspect_command(nested, str(root), scan)
                    consumed_until = pos + 2
                    break
            if interpreter == "node" and arg in ("-e", "--eval", "-p", "--print"):
                # The inline program has already been scanned for send operations.
                break
            if arg == "-c" and interpreter.startswith(("python", "pypy")):
                inspect_imports(tokens[pos + 1], {root}, scan)
                break
            if arg == "-m" and pos + 1 < len(tokens):
                module = root.joinpath(*tokens[pos + 1].split("."))
                for target in (module.with_suffix(".py"), module / "__main__.py"):
                    if scan.exists(target):
                        inspect_script(target, {root}, scan)
                break
            if arg in ("-c", "-lc", "-", "--help", "--version") or arg.startswith(("<", ">", "|")):
                break
            if arg.startswith("-"):
                continue
            path = path_for(arg, root, variables)
            inspect_script(path, {root, path.parent}, scan, cwd=root, interpreter=interpreter)
            break


def inspect_code(code, cwd):
    # Source text may contain regexes, comments and templates. Only pass actual
    # shell inputs to shlex. Scan the entire source for direct sends first.
    require(not SEND.search(code))
    words = code.split(None, 1)
    if not words:
        return
    first = words[0]
    if (INTERPRETER.fullmatch(Path(first).name) or first in ("cd", "env", "gswitch", "gws")
            or (first.startswith(("./", "../", "/")) and SCRIPT.fullmatch(first))):
        inspect_command(code, cwd)
        return
    scan = Scan()
    for start in COMMAND_START.finditer(code):
        quote = start[1]
        body = COMMAND_BODY[quote].match(code, start.end())
        require(body is not None)
        command = re.sub(r"""\\([\\'"`ntr\n])""", lambda m: ESCAPES.get(m[1], m[1]), body[1])
        inspect_command(command, cwd, scan)


def gws_operation(command):
    """Only an unambiguous, single literal helper invocation can be reviewed."""
    if "gmail" not in command or "gws" not in command:
        return
    words = shlex.split(command)
    profile = None
    if words[:2] == ["gswitch", "run"] and words[3:4] == ["--"]:
        profile = words[2]
        require(re.fullmatch(r"[a-zA-Z0-9_-]+", profile))
        words = words[4:]
    if words[:2] != ["gws", "gmail"] or words[2:3] not in (
        ["+send"], ["+reply"], ["+reply-all"], ["+forward"]
    ):
        return
    # Reject shell syntax, expansions and compound commands. Quoted literals are safe.
    require(re.fullmatch(r"""(?:[A-Za-z0-9_./@+,=:% -]|'[^']*'|"[^"$`\\!]*")+""", command))
    args = {"attachment_files": []}
    draft = False
    rest = iter(words[3:])
    for flag in rest:
        if flag in ("--draft", "--dry-run", "--help", "-h"):
            draft = True
        elif flag == "--html":
            args["html"] = True
        elif flag in ("-a", "--attach"):
            args["attachment_files"].append(next(rest))
        else:
            require(flag in ("--from", "--to", "--cc", "--bcc", "--body", "--subject", "--message-id"))
            key = flag[2:]
            value = next(rest)
            require(key not in args and not value.startswith("-"))
            args[key] = value
    if draft:
        return False
    require(words[2] == "+send" and "message-id" not in args and "html" not in args)
    args["from_address"] = args.pop("from")
    args["payload"] = {"mime_type": "text/plain", "body": {"content": args.pop("body")}}
    return ("gws" if profile is None else "gswitch " + profile), args


def operation(call):
    name = call.name.lower()
    if name in {"mcp__codex_apps__gmail_send_email", "mcp__gmail__send_email", "gmail_send_email",
                "mcp_gmail_send_email"}:
        return "Gmail", call.args
    if SEND.search(name) or ("gmail" in name and any(
        re.search(r"send|reply|forward", str(call.args.get(key, "")), re.I)
        for key in ("action", "method", "operation")
    )):
        raise ValueError("opaque send")
    if name == "manage_task" and call.args.get("Action") == "send_input":
        inspect_command(call.args["Input"], call.cwd)
    elif name in SHELL or name.endswith(("__exec_command", "__run_command", "__bash")):
        command, = [call.args[k] for k in ("command", "cmd", "CommandLine") if k in call.args]
        require(isinstance(command, str))
        parsed = gws_operation(command)
        if parsed is not None:
            return parsed or None
        inspect_command(command, call.args.get("workdir") or call.args.get("cwd") or call.cwd)
    elif name in CODE or name.endswith(("__js", "__execute_code", "__exec")):
        code, = [call.args[k] for k in ("code", "input", "script", "chars", "source") if k in call.args]
        if code or name != "write_stdin":
            require(isinstance(code, str))
            if name == "write_stdin":
                inspect_command(code, call.cwd)
            else:
                inspect_code(code, call.cwd)
    return None
