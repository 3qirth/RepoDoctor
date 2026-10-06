from pathlib import Path
from types import SimpleNamespace

import pytest

from repodoctor import analyzers, engine
from repodoctor.config import Settings
from repodoctor.models import Check
from repodoctor.workspace import Workspace


def test_read_only(tmp_path: Path) -> None:
    p = tmp_path / "setup.py"
    p.write_text(f"open({str(tmp_path / 'trap')!r},'w')")
    before = p.stat().st_mtime_ns
    report = engine.scan(tmp_path)
    assert [*tmp_path.iterdir()] == [p]
    assert p.stat().st_mtime_ns == before
    assert len(report.checks) == 7


def test_plugin(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def custom(w: Workspace) -> Check:
        return Check(name="custom", facts={"Count": len(w.files)})

    def broken(w: Workspace) -> Check:
        raise RuntimeError("sensitive exception")

    monkeypatch.setattr(
        analyzers,
        "entry_points",
        lambda **kw: [SimpleNamespace(name="custom", load=lambda: custom)],
    )
    monkeypatch.setitem(engine.BUILTINS, "docs", broken)
    report = engine.scan(tmp_path, settings=Settings(analyzers=["docs"]), extra=["custom"])
    assert report.checks[0].failed
    assert report.checks[0].unknowns
    assert "sensitive exception" not in report.model_dump_json()
    assert report.checks[1].facts["Count"] == 0
    assert report.score is None
    with pytest.raises(ValueError):
        engine.scan(tmp_path, extra=["absent"])


def test_repo_cannot_load_plugins(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        engine.scan(tmp_path, settings=Settings(analyzers=["my_plugin"]))
