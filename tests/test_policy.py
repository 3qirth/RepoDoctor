from pathlib import Path

import pytest

from repodoctor.config import CONFIG, EXAMPLE, Settings, load
from repodoctor.models import Check, Severity
from repodoctor.score import fails, score


def test_scores_and_gate() -> None:
    c = Check(name="demo")
    assert score(c.findings) == 100
    for level in Severity:
        c.add("test", level, "What", "Why", "How")
    assert score(c.findings) == 65
    assert score(c.findings * 5) == 0
    assert not fails(c.findings, None)
    assert fails(c.findings, Severity.critical)
    assert not fails(c.findings[:-1], Severity.critical)


def test_defaults_and_example(tmp_path: Path) -> None:
    assert load(tmp_path) == Settings()
    (tmp_path / CONFIG).write_text(EXAMPLE)
    assert load(tmp_path).fail_on == Severity.high


@pytest.mark.parametrize(
    "data", ["[broken", 'fail_on="normal"', "analyzers=[]", "limit=0", "max_file_bytes=1"]
)
def test_bad_policy(tmp_path: Path, data: str) -> None:
    (tmp_path / CONFIG).write_text(data)
    with pytest.raises(ValueError, match="Invalid"):
        load(tmp_path)
