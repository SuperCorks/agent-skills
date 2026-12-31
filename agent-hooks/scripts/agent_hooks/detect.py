"""Find email sends in a tool call without running commands, scripts or imports.

Judge what a command does, never which words it contains. Anything that can't be
read is left alone: uncertainty is not evidence of a send.
"""
from dataclasses import dataclass, field
from email.utils import getaddresses
from pathlib import Path
import re

from .hosts import require
from .programs import HELPERS, MAIL, SAFE_FLAGS, SEND_OPTION, SEND_URL, SEND_WORD, UNPARSED, Python, javascript
from .shell import ASSIGNMENT, assignment, expand, is_separator, literal, path_for, tokenize


# A send whose final text can't be read from the call.
OPAQUE = "opaque"


@dataclass(frozen=True)
class Email:
    """`action` is send, reply, reply-all or forward."""
    action: str
    to: tuple = ()
    cc: tuple = ()
    bcc: tuple = ()
    subject: str = ""
    body: str = ""
    html: bool = False
    files: tuple = ()
    thread: str = ""
    gws: bool = False


def addresses(value):
    values = [value] if isinstance(value, str) else value
    found = tuple(address.lower() for _, address in getaddresses(values) if address)
    require(all("@" in address for address in found))
    return found


SHELL = {"bash", "shell", "shell_command", "exec_command", "run_command", "powershell",
         "functions.exec_command", "terminal", "run_shell_command"}
INTERPRETER = re.compile(r"^(?:python(?:\d+(?:\.\d+)?)?|pypy3?|bash|sh|zsh|node)$")
SCRIPT = re.compile(r"\.(?:py|[cm]?js|sh|zsh)$")
RELEVANT = re.compile(
    r"\bgws\b|gws-account|mail|smtp|mutt|swaks|resend|\b(?:python[\d.]*|pypy3?|node|bash|zsh|sh)\b"
    r"|\.(?:py|[cm]?js|sh)\b", re.I)
PREFIXES = {"env", "sudo", "command", "exec", "nohup", "time", "nice", "caffeinate", "do", "then", "else", "if",
            "while", "until", "!", "{", "export"}
# These print or search text. Their arguments are never commands.
TEXT_TOOLS = {"echo", "printf", "grep", "egrep", "fgrep", "rg", "ag", "which", "type", "man", "whereis", "git", "gh",
              "sed", "awk", "jq", "cat", "head", "tail", "ls", "wc", "diff", "find", "open", "mv", "cp", "rm", "krnl"}
RUNNERS = {"eval", "ssh", "docker", "su", "watch", "script", "tmux", "xargs"}
MAILERS = {"sendmail", "mail", "mailx", "msmtp", "mutt", "neomutt", "swaks"}
HTTP = {"curl", "wget", "http", "https", "xh"}
# Commands that can't have changed a file this command later uses as the body.
PASSIVE = {"cd", "set", "echo", "cat", "ls", "pwd", "date", "test", "[", "export", "sleep", "true"}
VALUE_FLAGS = {"--to", "--cc", "--bcc", "--subject", "--body", "--message-id", "-a", "--attach"}
IGNORED_FLAGS = {"--from", "--format", "--sanitize", "--remove"}
# Only for commands whose quoting can't be parsed.
UNREADABLE = re.compile(
    r"(?m)(?:^|[;&|(])\s*(?:gswitch\s+run\s+\S+\s+--\s+)?gws\s+gmail\s+"
    r"(?:\+(?:send|reply|reply-all|forward)|users\s+(?:messages|drafts)\s+send)\b(?!.*--(?:draft|dry-run|help)\b)")


@dataclass
class Scan:
    sends: list = field(default_factory=list)
    # None means a write whose contents cannot be determined. Never use the
    # disk copy for such paths, even if a previous invocation inspected it.
    writes: dict = field(default_factory=dict)
    seen: set = field(default_factory=set)
    reads: int = 0
    active: bool = False

    def write(self, path, source):
        self.writes[path.resolve()] = source
        self.seen.clear()  # An imported helper may have changed.

    def exists(self, path):
        return path.is_file() or (bool(self.writes) and path.resolve() in self.writes)

    def text(self, path):
        """Contents at the time this command would use them."""
        path = path.expanduser().resolve()
        if path in self.writes:
            require(self.writes[path] is not None)
            return self.writes[path]
        require(path.is_file() and path.stat().st_size <= 512 * 1024)
        return path.read_text(encoding="utf-8")

    def body(self, path):
        """An email body from a file, unless an earlier program may have changed it."""
        require(path.resolve() in self.writes or not self.active)
        return self.text(path)

    def inspect(self, fn, *args, **kwargs):
        # A missing file or unsupported grammar is uncertainty, not a send.
        # Keep inspecting sibling commands and imports.
        try:
            fn(*args, **kwargs)
        except (OSError, SyntaxError, ValueError, IndexError, RuntimeError):
            pass


IMPORT = re.compile(r"(?m)^\s*(?:from|import)\s+([a-zA-Z_][\w.]*)")
IDENTIFIER = re.compile(r"[a-zA-Z_]\w*")


def inspect_imports(modules, roots, scan, names):
    """Look for local modules, including package initializers. Never import the code."""
    for module in modules:
        parts = module.split(".")
        for root in roots:
            for i in range(1, len(parts) + 1):
                target = root.joinpath(*parts[:i])
                for candidate in (target.with_suffix(".py"), target / "__init__.py"):
                    if scan.exists(candidate):
                        scan.inspect(inspect_script, candidate, roots, scan, names=names, imported=True)


def inspect_python(source, roots, scan, names=(), argv=(), imported=False):
    if not MAIL.search(source):
        # Nothing here can send. A local module it imports still might.
        inspect_imports(IMPORT.findall(source), roots, scan, set(IDENTIFIER.findall(source)))
        return
    try:
        program = Python(source, names, imported)
    except (SyntaxError, ValueError, RuntimeError):
        if UNPARSED.search(source):
            scan.sends.append(OPAQUE)
        return
    # A tool with a send option is only a send when that option is used.
    if not imported and SEND_OPTION.search(source) and not any(SEND_WORD.search(a) for a in argv):
        if "argparse" in source or "sys.argv" in source:
            return
    for found in program.sends():
        if found is True:
            scan.sends.append(OPAQUE)
        else:
            scan.inspect(inspect_command, found, str(min(roots, key=str)), scan)
    inspect_imports(program.imports(), roots, scan, program.used)


def inspect_script(path, roots, scan, *, cwd=None, interpreter="", names=(), argv=(), imported=False):
    path = path.expanduser().resolve()
    key = (path, cwd, interpreter)
    if key in scan.seen:
        return
    require(scan.reads < 40)
    scan.reads += 1
    scan.seen.add(key)
    source = scan.text(path)
    first = source.partition("\n")[0]
    if interpreter in ("bash", "sh", "zsh") or path.suffix in (".sh", ".zsh"):
        # Starting a script doesn't change the caller's working directory.
        inspect_command(source, str(cwd or path.parent), scan)
    elif interpreter.startswith(("python", "pypy")) or path.suffix == ".py" or "python" in first:
        inspect_python(source, {path.parent, *roots}, scan, names, argv, imported)
    elif not SEND_OPTION.search(source) or any(SEND_WORD.search(a) for a in argv):
        inspect_javascript(source, str(cwd or path.parent), scan)


def inspect_javascript(source, cwd, scan):
    if MAIL.search(source):
        for found in javascript(source):
            if found is True:
                scan.sends.append(OPAQUE)
            else:
                scan.inspect(inspect_command, found, cwd, scan)


def inspect_command(command, cwd, scan):
    if not isinstance(command, str) or not RELEVANT.search(command):
        return
    try:
        tokens, docs, texts = tokenize(command)
    except ValueError:
        if UNREADABLE.search(command):
            scan.sends.append(OPAQUE)
        return
    root = Path(cwd).expanduser()
    variables = {}
    start = 0
    for i in range(len(tokens) + 1):
        if i < len(tokens) and not is_separator(tokens[i]):
            continue
        segment = tokens[start:i]
        start = i + 1
        if not segment:
            continue
        if segment[0] == "cd" and len(segment) > 1:
            try:
                root = path_for(segment[1], root, variables)
            except (OSError, ValueError, RuntimeError):
                root = Path("/nonexistent")
            continue
        scan.inspect(inspect_segment, segment, root, variables, docs, texts, scan)
        if not (Path(segment[0]).name in PASSIVE or segment[0] in docs or ASSIGNMENT.fullmatch(segment[-1])):
            scan.active = True


def command_words(tokens):
    """Drop assignments, keywords and wrappers in front of the real command."""
    i = 0
    while i < len(tokens):
        if tokens[i] in ("timeout", "gtimeout"):
            i += 1
            while i < len(tokens) and tokens[i].startswith("-"):
                i += 1
            i += 1
        elif tokens[i] in PREFIXES or ASSIGNMENT.fullmatch(tokens[i]):
            i += 1
        else:
            break
    return tokens[i:]


def inspect_mail(words, root, variables, texts, scan):
    head = Path(words[0]).name
    if head in MAILERS and any(not w.startswith(("-h", "--help", "--version", ">")) for w in words[1:]):
        scan.sends.append(OPAQUE)
    elif head in HTTP and any(SEND_URL.search(w) for w in words):
        scan.sends.append(OPAQUE)
    elif head not in TEXT_TOOLS:
        for i, word in enumerate(words):
            if Path(word).name in ("gws", "gws-account.mjs") and "gmail" in words[i + 1:]:
                rest = words[words.index("gmail", i) + 1:]
                send = gws_send(rest, lambda w: literal(w, root, variables, texts, scan.body), root)
                if send:
                    scan.sends.append(send)
                break


def gws_send(rest, resolve, root):
    helper = next((i for i, word in enumerate(rest[:4]) if word in HELPERS), None)
    if helper is None:
        raw = any(a in ("messages", "drafts") and b == "send" for a, b in zip(rest, rest[1:]))
        return OPAQUE if raw and not SAFE_FLAGS & set(rest) else None
    values, html, unknown = [], False, False
    words = iter(rest[helper + 1:])
    for word in words:
        name, equals, value = word.partition("=")
        if word in SAFE_FLAGS:
            return None
        if word == "--html":
            html = True
        elif name in VALUE_FLAGS | IGNORED_FLAGS:
            values.append((name, value if equals else next(words, "")))
        elif word.startswith("-") and word != "--no-original-attachments":
            unknown = True
    found = {name: resolve(value) for name, value in values if name in VALUE_FLAGS - {"-a", "--attach"}}
    files = [resolve(value) for name, value in values if name in ("-a", "--attach")]
    if unknown or None in found.values() or None in files:
        return OPAQUE
    try:
        to, cc, bcc = (addresses(found.get(flag, "")) for flag in ("--to", "--cc", "--bcc"))
    except ValueError:
        return OPAQUE
    return Email(rest[helper][1:], to, cc, bcc, found.get("--subject", ""), found.get("--body", ""), html,
                 tuple(str(root / Path(f).expanduser()) for f in files), found.get("--message-id", ""), gws=True)


def inspect_segment(tokens, root, variables, docs, texts, scan):
    if tokens[0] in ("export", "local", "readonly"):
        tokens = tokens[1:] or tokens
    if tokens[0] == "unset":
        for name in tokens[1:]:
            variables.pop(name, None)
    for word in tokens:
        for inner in re.findall(r"\$\(((?:[^()]|\([^()]*\))*)\)", word):
            scan.inspect(inspect_command, inner, str(root), scan)
    if all(ASSIGNMENT.fullmatch(t) for t in tokens):
        for token in tokens:
            assignment([token], 0, root, variables)
        return
    words = command_words(tokens)
    if not words:
        return
    inspect_mail(words, root, variables, texts, scan)
    head = Path(words[0]).name
    if head in RUNNERS:
        for word in words[1:]:
            if " " in word:
                scan.inspect(inspect_command, word, str(root), scan)
    consumed_until = 0
    for i, word in enumerate(tokens):
        if i < consumed_until:
            continue
        if word in docs:
            target, source = docs[word]
            if target:
                scan.write(path_for(target.strip("'\""), root, variables), source)
            elif source is not None:
                inspect_python(source, {root}, scan)
            continue
        if word in (">", ">>") and i + 1 < len(tokens):
            scan.inspect(lambda: scan.write(path_for(tokens[i + 1], root, variables), None))
        interpreter = Path(word).name
        if not INTERPRETER.fullmatch(interpreter):
            if tokens[i:] == words and SCRIPT.search(expand(word, root, variables)):
                inspect_script(path_for(word, root, variables), {root}, scan, cwd=root, argv=words[1:])
            continue
        if head in TEXT_TOOLS:
            return
        consumed_until = inspect_interpreter(interpreter, tokens, i, root, variables, texts, scan)


def inspect_interpreter(interpreter, tokens, i, root, variables, texts, scan):
    """Inspect what an interpreter would run. Return the first unread token."""
    shell = interpreter in ("bash", "sh", "zsh")
    python = interpreter.startswith(("python", "pypy"))

    def inline(word):
        text = literal(word, root, variables, texts, scan.body)
        return word if text is None else text

    for pos in range(i + 1, len(tokens)):
        arg = tokens[pos]
        following = tokens[pos + 1] if pos + 1 < len(tokens) else ""
        # A grouped -c (e.g. zsh -lic) takes a command string.
        if shell and re.fullmatch(r"-[a-zA-Z]*c[a-zA-Z]*", arg):
            inspect_command(inline(following), str(root), scan)
            return pos + 2
        if python and arg == "-c":
            inspect_python(inline(following), {root}, scan, argv=tokens[pos + 2:])
            return pos + 2
        if interpreter == "node" and arg in ("-e", "--eval", "-p", "--print"):
            inspect_javascript(inline(following), str(root), scan)
            return pos + 2
        if arg == "-m" and python:
            module = root.joinpath(*following.split("."))
            for target in (module.with_suffix(".py"), module / "__main__.py"):
                if scan.exists(target):
                    inspect_script(target, {root}, scan, argv=tokens[pos + 2:])
            return len(tokens)
        if arg in ("-", "--help", "--version") or arg.startswith(("<", ">")):
            return pos
        if arg.startswith("-"):
            continue
        path = path_for(arg, root, variables)
        inspect_script(path, {root, path.parent}, scan, cwd=root, interpreter=interpreter, argv=tokens[pos + 1:])
        return pos + 1
    return len(tokens)


FIELDS = {"to", "cc", "bcc", "subject", "body", "payload", "attachment_files", "from", "from_address", "is_html",
          "thread_id", "message_id", "reply_message_id", "reply_to_message_id", "in_reply_to", "user_id"}


def inline_email(action, args):
    """Read a mail tool that takes the whole message, or report it as opaque."""
    try:
        require(set(args) <= FIELDS)
        payload = args.get("payload") or {"body": {"content": args.get("body")}}
        require(set(payload) <= {"mime_type", "body"} and set(payload["body"]) == {"content"})
        body = payload["body"]["content"]
        require(isinstance(body, str) and body.strip())
        html = bool(args.get("is_html")) or "html" in payload.get("mime_type", "")
        thread = next((str(args[k]) for k in sorted(args) if k.endswith(("message_id", "reply_to", "thread_id"))), "")
        to, cc, bcc = (addresses(args.get(k) or "") for k in ("to", "cc", "bcc"))
        return Email("reply" if thread and action == "send" else action, to, cc, bcc, args.get("subject") or "",
                     body, html, tuple(args.get("attachment_files") or ()), thread)
    except (KeyError, TypeError, ValueError, AttributeError):
        return OPAQUE


def words_of(name):
    return re.split(r"[^a-z]+", re.sub(r"([a-z])([A-Z])", r"\1_\2", name).lower())


def mail_action(name, args):
    """`send`, `reply`, `reply-all` or `forward` for a tool that delivers mail, else None."""
    words = words_of(name)
    if not {"gmail", "mail", "email", "emails", "outlook", "smtp"} & set(words):
        return None
    if {"create", "update", "save", "list", "get", "read", "search", "delete"} & set(words):
        return None
    for key in ("action", "method", "operation"):
        words += words_of(str(args.get(key, "")))
    if "reply" in words:
        return "reply-all" if "all" in words else "reply"
    return next((w for w in ("forward", "send") if w in words), None)


def find(call):
    """Every email this call would send, as an Email or OPAQUE."""
    scan, name, args = Scan(), call.name.lower(), call.args
    action = mail_action(call.name, args)
    if action:
        return [inline_email(action, args)]
    cwd = args.get("workdir") or args.get("cwd") or call.cwd
    code = next((args[k] for k in ("code", "input", "script", "chars", "source") if isinstance(args.get(k), str)), "")
    if name in SHELL or name.endswith(("__exec_command", "__run_command", "__bash")):
        command = next((args[k] for k in ("command", "cmd", "CommandLine") if k in args), "")
        if isinstance(command, list):
            command = command[-1] if command else ""
        scan.inspect(inspect_command, command, cwd, scan)
    elif name == "manage_task" and args.get("Action") == "send_input":
        scan.inspect(inspect_command, args.get("Input"), cwd, scan)
    elif name == "write_stdin":
        scan.inspect(inspect_command, code, cwd, scan)
    elif name in ("python", "execute_code"):
        scan.inspect(inspect_python, code, {Path(cwd)}, scan)
    elif name in ("js", "node_repl") or name.endswith("__js"):
        scan.inspect(inspect_javascript, code, cwd, scan)
    elif name in ("exec", "functions.exec"):
        # Codex runs this hook again for each command inside the script, with
        # its final text. Only a mail tool called from here needs a check now.
        for tool in re.findall(r"\btools\s*(?:\.\s*|\[\s*[\"'])(\w+)", code):
            if mail_action(tool, {}):
                scan.sends.append(OPAQUE)
    return scan.sends


def finished(call):
    """Emails a completed call sent, including commands inside a Codex script."""
    if call.name.lower() not in ("exec", "functions.exec"):
        return find(call)
    scan = Scan()
    inspect_javascript(str(call.args.get("code", "")), call.cwd, scan)
    return scan.sends
