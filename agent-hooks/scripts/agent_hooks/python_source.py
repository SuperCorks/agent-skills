"""Separate Python operations from data without evaluating the program."""
import ast


# Strings can themselves be instructions, URLs, method names or command argv.
# Keep those arguments, including values assigned before the call.
EXECUTORS = {
    "exec", "eval", "compile", "getattr", "system", "popen", "Popen", "spawn",
    "run", "call", "check_call", "check_output", "getoutput", "getstatusoutput",
    "create_subprocess_exec", "create_subprocess_shell", "exec_command",
    "request", "post", "urlopen", "Request", "build", "invoke", "execute", "dispatch",
}
DISPLAY = {"print", "log", "debug", "info", "warning", "error", "err", "warn",
           "ValueError", "TypeError", "RuntimeError", "AssertionError", "add_argument"}


def call_name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ""


def dependencies(pending, bindings):
    # Traverse each dependency once, even for cyclic assignments. Leave all
    # executable nodes intact, including expressions embedded in f-strings.
    keep = set()
    while pending:
        node = pending.pop()
        if node in keep:
            continue
        keep.add(node)
        if isinstance(node, ast.Name):
            pending.extend(bindings.pop(node.id, ()))
        pending.extend(ast.iter_child_nodes(node))
    return keep


def executable_source(tree):
    """Project a freshly parsed tree for the existing send and intent detectors."""
    bindings = {}
    calls = []
    strings = []
    aliases = set(EXECUTORS)
    for node in ast.walk(tree):
        if isinstance(node, ast.alias) and node.name in EXECUTORS and node.asname:
            aliases.add(node.asname)
        elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.NamedExpr, ast.AugAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name) and node.value is not None:
                    bindings.setdefault(target.id, []).append(node.value)
        elif isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes)):
            strings.append(node)
        elif isinstance(node, ast.Call):
            calls.append(node)

    # A custom wrapper may execute a literal command or argv too. Check its
    # inputs for concrete send signatures without treating field names in
    # validation data as intent to deliver a message.
    commands = [call for call in calls if call_name(call.func) in aliases]
    other = [call for call in calls if call_name(call.func) not in DISPLAY]
    reachable = dependencies(other + commands, bindings.copy())
    for node in strings:
        if node not in reachable:
            node.value = ""
    # An identifier in a condition or a function declaration is not a call.
    # Only callable names and arguments used for execution inform Jev.
    keep = dependencies(commands, bindings)
    clues = [call_name(call.func) for call in calls]
    clues.extend(str(node.value) for node in strings if node in keep)
    return ast.unparse(tree), " ".join(clues)
