import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from repodoctor import __version__
from repodoctor.cli import app
from repodoctor.config import CONFIG

runner = CliRunner()


def test_version_and_help() -> None:
    assert __version__ in runner.invoke(app, ["--version"]).stdout
    assert "scan" in runner.invoke(app, ["--help"]).stdout


def test_policy(tmp_path: Path) -> None:
    path = str(tmp_path)
    assert runner.invoke(app, ["init", path]).exit_code == 0
    assert runner.invoke(app, ["init", path]).exit_code == 2
    assert json.loads(runner.invoke(app, ["config", path]).stdout)["fail_on"] == "high"
    (tmp_path / CONFIG).write_text("not toml")
    assert runner.invoke(app, ["scan", path]).exit_code == 2
    assert runner.invoke(app, ["scan", path, "--defaults"]).exit_code == 0


@pytest.mark.parametrize(("level", "code"), [("high", 1), ("critical", 0), ("bad", 2)])
def test_threshold(tmp_path: Path, level: str, code: int) -> None:
    (tmp_path / "settings").write_text("secret = " + "d" * 20)
    result = runner.invoke(
        app, ["scan", str(tmp_path), "--offline", "--format", "json", "--fail-on", level]
    )
    assert result.exit_code == code
    if code != 2:
        assert json.loads(result.stdout)["findings"][0]["severity"] == "high"


def test_bundle(tmp_path: Path) -> None:
    repo = tmp_path / "sample"
    repo.mkdir()
    out = tmp_path / "results"
    args = ["scan", str(repo), "--bundle", str(out), "--fail-on", "low"]
    assert runner.invoke(app, args).exit_code == 1
    assert sorted(p.suffix for p in out.iterdir()) == [".html", ".json", ".md", ".sarif"]
    assert runner.invoke(app, args).exit_code == 2


def test_html_and_overwrite(tmp_path: Path) -> None:
    out = tmp_path / "report.html"
    args = ["scan", str(tmp_path), "--format", "html", "--output", str(out)]
    assert runner.invoke(app, args).exit_code == 0
    assert "Built by 3qirth" in out.read_text(encoding="utf-8")
    assert runner.invoke(app, args).exit_code == 2
    assert runner.invoke(app, ["scan", str(tmp_path / "missing")]).exit_code == 2
