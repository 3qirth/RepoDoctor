from pathlib import Path

import pytest

from repodoctor.analyzers import docs, secrets
from repodoctor.config import Settings
from repodoctor.workspace import Workspace


@pytest.mark.parametrize(
    "value",
    [
        "ghp_" + "a" * 36,
        "AKIA" + "Z" * 16,
        "-----BEGIN " + "RSA PRIVATE KEY-----",
        "password=" + "a" * 16,
    ],
)
def test_no_source_in_findings(tmp_path: Path, value: str) -> None:
    (tmp_path / "settings").write_text("first line\n" + value)
    w = Workspace(tmp_path, Settings())
    w.index()
    result = secrets.analyze(w)
    assert result.findings[0].line == 2
    assert value not in result.model_dump_json()


@pytest.mark.parametrize(
    "text",
    ["password = os.getenv('PASSWORD')", "token: " + chr(36) + "{TOKEN}", "token: short"],
)
def test_ignore_references(text: str) -> None:
    assert secrets.classify(text) is None


def test_docs(tmp_path: Path) -> None:
    (tmp_path / ".github").mkdir()
    (tmp_path / ".github/SECURITY.md").write_text("Private contact")
    (tmp_path / "COPYING").write_text("License")
    (tmp_path / "readme.rst").touch()
    w = Workspace(tmp_path, Settings())
    w.index()
    assert [f.rule for f in docs.analyze(w).findings] == [
        "docs.empty-readme",
        "docs.missing-contributing",
    ]
