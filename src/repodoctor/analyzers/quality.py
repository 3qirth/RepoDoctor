import ast
import hashlib
import warnings

from ..models import Check
from ..workspace import Workspace

Function = ast.FunctionDef | ast.AsyncFunctionDef


def complexity(fn: Function) -> int:
    stack = list(fn.body)
    total = 1
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(node, ast.BoolOp):
            total += len(node.values) - 1
        elif isinstance(node, ast.comprehension):
            total += 1 + len(node.ifs)
        elif isinstance(
            node,
            (
                ast.If,
                ast.For,
                ast.AsyncFor,
                ast.While,
                ast.IfExp,
                ast.ExceptHandler,
                ast.match_case,
            ),
        ):
            total += 1
        stack.extend(ast.iter_child_nodes(node))
    return total


def analyze(w: Workspace) -> Check:
    result = Check(name="quality")
    seen = set()
    functions = 0
    parsed = 0
    for path in w.files:
        if not path.endswith((".py", ".pyi")):
            continue
        text = w.read(path)
        if text is None:
            result.unknown("Some Python sources were unreadable.")
            continue
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                tree = ast.parse(text)
        except (ValueError, SyntaxError, RecursionError):
            result.unknown(f"Cannot parse {path}.")
            continue
        parsed += 1
        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                result.add(
                    "bare-except",
                    "low",
                    "Bare exception handler",
                    "This can intercept shutdown signals.",
                    "Catch specific exceptions and preserve context.",
                    path,
                    node.lineno,
                )
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            functions += 1
            branches = complexity(node)
            if branches > w.settings.complexity:
                result.add(
                    "complexity",
                    "medium",
                    f"Function complexity is {branches}",
                    f"The configured limit is {w.settings.complexity}. More branches require more test cases.",
                    "Split decisions into small functions and test edge cases.",
                    path,
                    node.lineno,
                )
            if (node.end_lineno or node.lineno) - node.lineno >= 80:
                result.add(
                    "length",
                    "low",
                    "Function exceeds 80 lines",
                    "Long functions often combine unrelated tasks.",
                    "Extract a cohesive step into a named helper.",
                    path,
                    node.lineno,
                )
            if len(node.body) >= 4:
                digest = hashlib.sha256(
                    ast.dump(ast.Module(body=node.body, type_ignores=[])).encode()
                ).digest()
                if digest in seen:
                    result.add(
                        "duplicate",
                        "medium",
                        "Repeated function body",
                        "Identical implementations can drift apart.",
                        "Consider extracting the shared behavior.",
                        path,
                        node.lineno,
                    )
                seen.add(digest)
    if not parsed:
        result.unknown("No parseable Python sources.")
    result.facts = {"Python files": parsed, "Functions": functions}
    return result
