import json
from io import StringIO
from pathlib import Path

from rich.console import Console

from repodoctor.dashboard import dashboard
from repodoctor.engine import scan
from repodoctor.formats import as_json, sarif
from repodoctor.reports import markdown, terminal


def test_output(tmp_path: Path) -> None:
    key = "ghp_" + "r" * 36
    (tmp_path / "file name.txt").write_text(key)
    report = scan(tmp_path)
    output = StringIO()
    terminal(report, Console(file=output, width=120))
    for content in [
        as_json(report),
        sarif(report),
        markdown(report),
        dashboard(report),
        output.getvalue(),
    ]:
        assert key not in content
        assert "redacted" in content
    result = json.loads(sarif(report))["runs"][0]["results"][0]
    assert result["level"] == "error"
    assert (
        result["locations"][0]["physicalLocation"]["artifactLocation"]["uri"]
        == "file%20name.txt"
    )
    data = json.loads(as_json(report))
    assert data["score"] == 100 - sum(f["deduction"] for f in data["findings"])


def test_escaping(tmp_path: Path) -> None:
    report = scan(tmp_path)
    report.repository = "<script>alert(1)</script>@name"
    assert "<script>alert" not in dashboard(report)
    assert "&lt;script&gt;" in dashboard(report)
    assert "@name" not in markdown(report)
