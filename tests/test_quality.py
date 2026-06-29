import ast
from pathlib import Path

from repodoctor.analyzers.quality import analyze, complexity
from repodoctor.config import Settings
from repodoctor.workspace import Workspace


def test_inner_scope() -> None:
    tree = ast.parse("def f():\n def g():\n  if x and y: pass\n return g")
    outer, inner = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
    assert complexity(outer) == 1
    assert complexity(inner) == 3


def test_quality(tmp_path: Path) -> None:
    body = "():\n a=1\n b=2\n if a: pass\n return b\n"
    (tmp_path / "a.py").write_text(
        "def f" + body + "async def g" + body + "try: pass\nexcept: pass"
    )
    (tmp_path / "b.py").write_text("invalid(")
    w = Workspace(tmp_path, Settings(complexity=1))
    w.index()
    check = analyze(w)
    assert check.unknowns
    assert [f.rule for f in check.findings].count("quality.complexity") == 2
    assert {"quality.duplicate", "quality.bare-except"} <= {f.rule for f in check.findings}
