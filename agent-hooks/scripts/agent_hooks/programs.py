"""Find mail calls in Python and JavaScript source without running it.

Only calls count. Names, comments, strings and test data that mention mail don't.
"""
import ast
import re


# Libraries and names without which a program can't match any rule below.
MAIL = re.compile(r"gmail|smtp|mail|resend|\bses\b|\b(?:messages|drafts)\s*\(", re.I)
HELPERS = {"+send", "+reply", "+reply-all", "+forward"}
SAFE_FLAGS = {"--draft", "--dry-run", "--help", "-h"}
SEND_URL = re.compile(
    r"gmail/v1/users/[^/\s]+/(?:messages|drafts)/send|/v3/mail/send|api\.resend\.com/emails|\bsmtps?://", re.I)
EXECUTORS = {
    "system", "popen", "Popen", "run", "call", "check_call", "check_output", "getoutput",
    "getstatusoutput", "create_subprocess_exec", "create_subprocess_shell", "exec_command",
}
REQUESTS = {"post", "request", "urlopen", "Request"}
# A tool that offers sending as an option only sends when that option is used.
SEND_OPTION = re.compile(r"""["'](?:--)?(?:send|reply|forward|deliver)[\w-]*["']""")
SEND_WORD = re.compile(r"send|reply|forward|deliver", re.I)


def is_mail_argv(words, source):
    """`words` holds adjacent string arguments, with None for anything dynamic."""
    if SAFE_FLAGS & set(words):
        return False
    for first, second in zip(words, words[1:]):
        if first == "gmail" and second in HELPERS:
            return True
        if first in ("messages", "drafts") and second == "send" and re.search(r"\bgws\b|gmail", source, re.I):
            return True
    return False


def name_of(node):
    if isinstance(node, ast.Name):
        return node.id
    return node.attr if isinstance(node, ast.Attribute) else ""


def flatten(node):
    """Text of a string expression, with dynamic parts as an unresolved variable."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(p.value if isinstance(p, ast.Constant) else "$DYNAMIC" for p in node.values)
    return None


def reachable(tree, names, imported):
    """Nodes that can run: top-level code, plus definitions something refers to."""
    definitions, pending, nodes = {}, [], []
    for statement in tree.body:
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            definitions.setdefault(statement.name, []).append(statement)
        elif imported and isinstance(statement, ast.If) and "__main__" in ast.dump(statement.test):
            continue
        else:
            pending.append(statement)
    used = set(names)
    while pending or used & set(definitions):
        for statement in pending:
            for node in ast.walk(statement):
                nodes.append(node)
                used.add(name_of(node))
        pending = [d for name in used & set(definitions) for d in definitions.pop(name)]
    return nodes, used


class Python:
    """One parsed module. `names` are the identifiers an importer refers to."""

    def __init__(self, source, names=(), imported=False):
        self.source = source
        self.tree = ast.parse(source)
        self.nodes, self.used = reachable(self.tree, names, imported)
        self.bindings, self.defined, self.executors = {}, set(), set(EXECUTORS)
        for node in ast.walk(self.tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.defined.add(node.name)
            elif isinstance(node, ast.alias) and node.asname and node.name in EXECUTORS:
                self.executors.add(node.asname)
            elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.NamedExpr)) and node.value is not None:
                for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                    if isinstance(target, ast.Name):
                        self.bindings.setdefault(target.id, []).append(node.value)
        # A local function that launches a process is a launcher too.
        for node in ast.walk(self.tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and any(
                isinstance(c, ast.Call) and name_of(c.func) in EXECUTORS for c in ast.walk(node)
            ):
                self.executors.add(node.name)

    def values(self, node, depth=0):
        """The node, or what its name was assigned."""
        if isinstance(node, ast.Name) and node.id in self.bindings and depth < 5:
            for value in self.bindings[node.id]:
                yield from self.values(value, depth + 1)
        else:
            yield node

    def through_mail(self, node, depth=0):
        """Whether a `.send` hangs off messages(), drafts() or an email client."""
        while depth < 20:
            depth += 1
            if isinstance(node, ast.Call):
                if name_of(node.func) in ("messages", "drafts"):
                    return True
                node = node.func
            elif isinstance(node, ast.Attribute):
                if node.attr in ("Emails", "emails"):
                    return True
                node = node.value
            elif isinstance(node, ast.Name):
                return any(v is not node and self.through_mail(v, depth) for v in self.values(node))
            else:
                return False
        return False

    def sends(self):
        """Yield True for a mail call, or a shell command for the caller to inspect."""
        if not MAIL.search(self.source):
            return
        for call in self.nodes:
            if not isinstance(call, ast.Call):
                continue
            name = name_of(call.func)
            method = isinstance(call.func, ast.Attribute)
            if method and name == "send" and self.through_mail(call.func.value):
                yield True
            if method and name in ("send_message", "sendmail") and re.search(r"\w*smtp", self.source, re.I):
                yield True
            if method and name in ("send_email", "send_raw_email") and re.search(r"boto3|\bses", self.source, re.I):
                yield True
            args = [v for a in [*call.args, *(k.value for k in call.keywords)] for v in self.values(a)]
            if name in REQUESTS and any(SEND_URL.search(flatten(a) or "") for a in args):
                yield True
            launcher = name in self.executors
            unknown = isinstance(call.func, ast.Name) and name not in self.defined
            if not (launcher or unknown):
                continue
            rows = [call.args] + [a.elts for a in args if isinstance(a, (ast.List, ast.Tuple))]
            if any(is_mail_argv([flatten(n) for n in row], self.source) for row in rows):
                yield True
            for row in rows:
                yield from (flatten(b) for a, b in zip(row, row[1:]) if flatten(a) in ("-c", "-lc") and flatten(b))
            if launcher or name in ("exec", "eval"):
                for text in filter(None, map(flatten, args)):
                    if name in ("exec", "eval"):
                        yield from Python(text).sends()
                    else:
                        yield text

    def imports(self):
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Import):
                yield from (alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    yield node.module
                for alias in node.names:
                    yield f"{node.module or ''}.{alias.name}".lstrip(".")


UNPARSED = re.compile(r"\b(?:messages|drafts)\s*\(\s*\)\s*\.\s*send\s*\(")

STRING = r"""'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*"|`(?:[^`\\]|\\.)*`"""
LITERAL = re.compile(STRING, re.S)
SKIPPED = re.compile(STRING + r"|//[^\n]*|/\*.*?\*/", re.S)
GMAIL_CALL = re.compile(r"\b(?:messages|drafts)\s*\.\s*send\s*\(")
TRANSPORT_CALL = re.compile(r"\.\s*sendMail\s*\(")
EMAILS_CALL = re.compile(r"\bemails\s*\.\s*send\s*\(")
ARGV = re.compile(
    r"""["'`]gmail["'`]\s*,\s*["'`]\+(?:send|reply|reply-all|forward)["'`]"""
    r"""|["'`](?:messages|drafts)["'`]\s*,\s*["'`]send["'`]""")
# A literal in one of these positions is run as a shell command.
LAUNCH = re.compile(
    r"""(?:\b(?:cmd|command|CommandLine)["']?\s*:|\b(?:exec|execSync|system|exec_command)\s*\(|\)\s*\()\s*$""")
ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\n": ""}


def javascript(source):
    """Yield True for a mail call, or a shell command for the caller to inspect."""
    code = SKIPPED.sub(lambda m: m[0][0] * 2 if m[0][0] in "'\"`" else " ", source)
    if re.search(r"gmail|googleapis", source, re.I) and GMAIL_CALL.search(code):
        yield True
    if re.search(r"nodemailer|createTransport", source) and TRANSPORT_CALL.search(code):
        yield True
    if re.search(r"\bresend\b", source, re.I) and EMAILS_CALL.search(code):
        yield True
    argv = ARGV.search(source)
    if argv and re.search(r"\bgws\b|gmail", source) and not re.search(
        r"--(?:draft|dry-run|help)\b", source[argv.end():argv.end() + 400]
    ):
        yield True
    for match in LITERAL.finditer(source):
        body = match[0][1:-1]
        if LAUNCH.search(source[max(0, match.start() - 40):match.start()]) or re.match(r"\s*(?:gws|gswitch)\s", body):
            yield re.sub(r"\\(.)", lambda m: ESCAPES.get(m[1], m[1]), body, flags=re.S)
