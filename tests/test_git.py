import shutil
import subprocess
from pathlib import Path

import pytest

from repodoctor.analyzers.maintenance import analyze
from repodoctor.config import Settings
from repodoctor.workspace import Workspace


def test_missing_history(tmp_path: Path) -> None:
    assert analyze(Workspace(tmp_path, Settings())).unknowns


@pytest.mark.skipif(not shutil.which("git"), reason="requires git")
def test_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def run(*args: str) -> None:
        subprocess.run(
            [
                "git",
                "-c",
                "user.name=Test",
                "-c",
                "user.email=user@example.org",
                "-c",
                "commit.gpgsign=false",
                *args,
            ],
            cwd=tmp_path,
            check=True,
        )

    run("init")
    run("commit", "--allow-empty", "-m", "fixture")
    run("tag", "v1")
    w = Workspace(tmp_path, Settings())
    result = analyze(w)
    assert result.facts["Local tags"] == 1
    assert result.facts["Commits sampled"] == 1
    assert "user@example.org" not in result.model_dump_json()
    monkeypatch.setattr(shutil, "which", lambda _: None)
    assert analyze(w).unknowns
