"""Identify candidate operations without running commands, scripts or imports."""
import ast
from dataclasses import dataclass, field
from pathlib import Path
import re
import shlex

from .hosts import require
from .intent import Block, Evidence
from .python_source import executable_source
from .shell import LITERAL_DOLLAR, SEPARATORS, assignment, drive_evidence, expand, path_for, tokenize


# These are detectors, never proof of authorization.
SEND = re.compile(
    r"(?:gmail|mail|email)[\w._/-]*?(?:send(?!ing_addresses)|forward|reply)"
    r"|(?:send|forward|reply)[\w._/-]*?(?:mail|draft)"
    r"|(?:drafts|messages)\s*(?:\(\s*\))?\s*[./\s]+send\b"
    r"|gmail\s+(?:\+send|\+reply(?:-all)?|\+forward)\b"
    r"|\b(?:sendmail|send_email|send_raw_email)\s*\("
    r"|(?:drafts|messages)\s*\(\s*\)[\s\S]{0,4096}?\.send\s*\("
    r"|['\"](?:drafts|messages)['\"]\s*,\s*['\"]send['\"]"
    r"|['\"]gmail['\"]\s*,\s*['\"]\+(?:send|reply|forward)"
    r"|\b(?:smtp(?:_ssl)?|smtplib|nodemailer)\b[\s\S]{0,4096}?\b(?:send_message|sendmail|send|sendMail)\s*\("
    r"|(?:^|[;&|\s/])(?:sendmail|mailx|msmtp)\s",
    re.I,
)
READ_ONLY = re.compile(r"^(?:rg|grep|cat|head|tail|ls|wc|git\s+(?:show|diff|log|status))\s")


def literal_read(command):
    # A single data-only read can mention a send API. Substitutions, pipelines,
    # redirects and utility flags that can run another process do not qualify.
    return (READ_ONLY.match(command.lstrip()) and not re.search(
        r"[;&|<>$`\\\n\r]|--(?:pre|exec|pager|ext-diff|textconv|output)|\s-c\s", command))


def reject_send(text, reason):
    if SEND.search(text):
        raise Block(reason)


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


def imports(tree, source):
    for node in ast.walk(tree):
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
                raise Block("script")


@dataclass
class Scan(Evidence):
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

    def inspect(self, fn, *args, **kwargs):
        # A missing file or unsupported grammar is uncertainty, not a send.
        # Keep inspecting sibling commands and imports for positive evidence.
        try:
            fn(*args, **kwargs)
        except (OSError, SyntaxError, ValueError, IndexError, RuntimeError):
            self.incomplete = True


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
    if interpreter in ("bash", "sh", "zsh") or path.suffix in (".sh", ".zsh"):
        # Starting a script doesn't change the caller's working directory.
        inspect_command(source, str(cwd or path.parent), scan)
        return
    elif (interpreter.startswith(("python", "pypy")) or path.suffix == ".py"
          or "python" in source.partition("\n")[0]):
        inspect_python(source, {path.parent, *roots}, scan)
    else:
        reject_send(source, "script")
        scan.observe(source)


def inspect_python(source, roots, scan):
    try:
        tree = ast.parse(source)
        operations, clues = executable_source(tree)
    except (SyntaxError, ValueError, RuntimeError):
        # A parse failure must not hide a recognizable operation.
        reject_send(source, "script")
        scan.observe(source)
        raise
    reject_send(operations, "script")
    scan.observe(clues)
    # Look for local modules, including package initializers. Never import the code.
    for module in imports(tree, operations):
        parts = module.split(".")
        for root in roots:
            for i in range(1, len(parts) + 1):
                target = root.joinpath(*parts[:i])
                for candidate in (target.with_suffix(".py"), target / "__init__.py"):
                    if scan.exists(candidate):
                        scan.inspect(inspect_script, candidate, roots, scan)


def shell_evidence(command, tokens, docs):
    """Leave literal Python bodies to inspect_python at their execution point."""
    # Unknown shell expansion or non-Python generated files need the raw scan.
    if "$(" in command or "`" in command or any(
        source is None or (target and not target.strip("'\"").endswith(".py"))
        for target, source in docs.values()
    ):
        return command, tokens
    visible = list(tokens)
    for i, word in enumerate(tokens):
        if word == "-c" and i and i + 1 < len(tokens):
            pos = i - 1
            while pos and re.fullmatch(r"-[BEsSIuOq]+", tokens[pos]):
                pos -= 1
            interpreter = Path(tokens[pos]).name
            if INTERPRETER.fullmatch(interpreter) and interpreter.startswith(("python", "pypy")):
                visible[i + 1] = ""
    if docs or visible != tokens:
        return " ".join(visible), visible
    return command, tokens


def inspect_command(command, cwd, scan):
    require(isinstance(command, str) and command.strip())
    if literal_read(command):
        return
    if "gws" in command and "gmail" in command:
        try:
            if gws_operation(command) is False:
                return
        except (ValueError, StopIteration, KeyError):
            pass  # Still scan the full command and any executable operands.
    if not (SCRIPT.search(command) or re.search(r"\b(?:gws|python[\d.]*|pypy3?|node|bash|zsh|sh)\b", command)):
        reject_send(command, "command")
        scan.observe(command)
        return
    root = Path(cwd).expanduser()
    try:
        tokens, docs = tokenize(command)
        evidence = drive_evidence(command)
        projected = tokens if evidence == command else tokenize(evidence)[0]
    except ValueError:
        reject_send(command, "command")
        scan.observe(command)
        scan.incomplete = True
        inspect_visible_imports(command, root, scan)
        return
    visible, words = shell_evidence(evidence, projected, docs)
    reject_send(visible, "command")
    scan.observe(visible)
    variables = {}
    scan.send_flag |= "--send" in tokens
    reject_send(" ".join(words), "command")
    start = 0
    for i in range(len(tokens) + 1):
        if i == len(tokens) or tokens[i] in SEPARATORS:
            segment = tokens[start:i]
            if segment and segment[0] == "cd" and len(segment) > 1:
                try:
                    root = path_for(segment[1], root, variables)
                except (OSError, ValueError, RuntimeError):
                    root = Path(".")
                    scan.incomplete = True
            elif segment:
                scan.inspect(inspect_segment, segment, root, variables, docs, scan)
            start = i + 1
    if scan.incomplete and ">" in command:
        inspect_visible_imports(command, Path(cwd), scan)
    if scan.incomplete and words is not projected:
        # An unresolved path or an earlier parse failure can prevent a
        # deferred Python body from reaching inspect_python.
        reject_send(evidence, "command")
        scan.observe(evidence)


def inspect_visible_imports(command, root, scan):
    # An unsupported redirection can still contain an identifiable local
    # Python import. Do not lose that evidence when the full body is unknown.
    for module in re.findall(r"\b(?:from|import)\s+([a-zA-Z_]\w*(?:\.\w+)*)", command)[:40]:
        scan.inspect(inspect_python, "import " + module, {root}, scan)


def inspect_segment(tokens, root, variables, docs, scan):
    consumed_until = 0
    for i, word in enumerate(tokens):
        if i < consumed_until:
            continue
        if word in docs:
            target, source = docs[word]
            if target:
                require(not (target.startswith("'") and "$" in target))
                name, = shlex.split(target)
                scan.write(path_for(name, root, variables), source)
            else:
                require(source is not None)
                inspect_python(source, {root}, scan)
            continue
        if i == 0 and assignment(tokens, i, root, variables):
            continue
        if i == 0 and word == "unset":
            for name in tokens[1:]:
                variables.pop(name, None)
        if word in (">", ">>") and i + 1 < len(tokens):
            if SCRIPT.search(expand(tokens[i + 1], root, variables)):
                scan.write(path_for(tokens[i + 1], root, variables), None)
        # Retain script inspection for other launchers that take -c or -lc.
        if word in ("-c", "-lc") and i + 1 < len(tokens) and SCRIPT.search(tokens[i + 1]):
            inspect_command(tokens[i + 1], str(root), scan)
        interpreter = Path(word).name
        if not INTERPRETER.fullmatch(interpreter):
            if i == 0 and word.startswith(("./", "/", "../", "$")) and SCRIPT.search(expand(word, root, variables)):
                inspect_script(path_for(word, root, variables), {root}, scan, cwd=root)
            continue
        if i and (tokens[0] in ("which", "type", "echo", "printf") or tokens[:2] == ["command", "-v"]):
            continue
        for pos in range(i + 1, len(tokens)):
            arg = tokens[pos]
            if interpreter in ("bash", "sh", "zsh"):
                if arg == "--":
                    if pos + 1 < len(tokens):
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
                inspect_python(tokens[pos + 1], {root}, scan)
                consumed_until = pos + 2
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


def inspect_code(code, cwd, scan):
    # Check each command in its shell context and check all surrounding code
    # for direct sends. JavaScript is not shell syntax.
    words = code.split(None, 1)
    if not words:
        return
    first = words[0]
    if (INTERPRETER.fullmatch(Path(first).name) or first in ("cd", "env", "gswitch", "gws")
            or (first.startswith(("./", "../", "/")) and SCRIPT.fullmatch(first))):
        inspect_command(code, cwd, scan)
        return
    end = 0
    for start in COMMAND_START.finditer(code):
        if start.start() < end:
            continue
        quote = start[1]
        body = COMMAND_BODY[quote].match(code, start.end())
        if body is None:
            scan.incomplete = True
            continue
        reject_send(code[end:start.end()], "command")
        command = re.sub(r"""\\([\\'"`ntr\n])""", lambda m: ESCAPES.get(m[1], m[1]), body[1])
        scan.inspect(inspect_command, command, cwd, scan)
        end = body.end()
    reject_send(code[end:], "command")
    if end == 0:
        scan.observe(code)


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


def operation(call, scan):
    name = call.name.lower()
    if name in {"mcp__codex_apps__gmail_send_email", "mcp__gmail__send_email", "gmail_send_email",
                "mcp_gmail_send_email"}:
        return "Gmail", call.args
    if SEND.search(name) or ("gmail" in name and any(
        re.search(r"send|reply|forward", str(call.args.get(key, "")), re.I)
        for key in ("action", "method", "operation")
    )):
        raise Block("tool")
    if name == "manage_task" and call.args.get("Action") == "send_input":
        scan.inspect(inspect_command, call.args["Input"], call.cwd, scan)
    elif name in SHELL or name.endswith(("__exec_command", "__run_command", "__bash")):
        command, = [call.args[k] for k in ("command", "cmd", "CommandLine") if k in call.args]
        require(isinstance(command, str))
        try:
            parsed = gws_operation(command)
        except (ValueError, StopIteration, KeyError):
            if re.search(r"gmail\s+\+(?:send|reply|forward)", command):
                raise Block("draft")
            parsed = None
        if parsed is not None:
            return parsed or None
        scan.inspect(inspect_command, command, call.args.get("workdir") or call.args.get("cwd") or call.cwd, scan)
    elif name in CODE or name.endswith(("__js", "__execute_code", "__exec")):
        code, = [call.args[k] for k in ("code", "input", "script", "chars", "source") if k in call.args]
        if code or name != "write_stdin":
            require(isinstance(code, str))
            if name == "write_stdin":
                scan.inspect(inspect_command, code, call.cwd, scan)
            elif name == "python":
                scan.inspect(inspect_python, code, {Path(call.cwd)}, scan)
            else:
                scan.inspect(inspect_code, code, call.cwd, scan)
    return None
