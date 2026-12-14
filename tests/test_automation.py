from pathlib import Path

import pytest

from repodoctor.analyzers import ci, testing
from repodoctor.config import Settings
from repodoctor.workspace import Workspace


@pytest.mark.parametrize(
    ("path", "data", "expected"),
    [
        ("coverage.xml", '<coverage line-rate="0.74"/>', "74.0%"),
        ("coverage.json", '{"totals":{"percent_covered":0}}', "0%"),
        ("coverage.xml", '<coverage line-rate="nan"/>', None),
        ("coverage.xml", '<!DOCTYPE x><coverage line-rate="0"/>', None),
        ("coverage.json", '{"totals":{"percent_covered":101}}', None),
        ("coverage.json", "{", None),
    ],
)
def test_reports(tmp_path: Path, path: str, data: str, expected: str | None) -> None:
    (tmp_path / path).write_text(data)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_math.py").write_text("import pytest")
    w = Workspace(tmp_path, Settings())
    w.index()
    check = testing.analyze(w)
    assert check.facts.get(path) == expected
    assert check.facts["Frameworks"] == "pytest"
    assert bool(check.unknowns) == (expected is None)


@pytest.mark.parametrize(
    "body",
    [
        "jobs: [",
        "on: push\njobs: {}",
        "on: push\non: push",
        "on: &a [*a]",
        "on: push\njobs: {a: 1}",
    ],
)
def test_malformed_workflow(tmp_path: Path, body: str) -> None:
    folder = tmp_path / ".github/workflows"
    folder.mkdir(parents=True)
    (folder / "ci.yaml").write_text(body)
    w = Workspace(tmp_path, Settings())
    w.index()
    assert "ci.invalid" in [f.rule for f in ci.analyze(w).findings]


def test_trust_boundary(tmp_path: Path) -> None:
    folder = tmp_path / ".github/workflows"
    folder.mkdir(parents=True)
    (folder / "ci.yml").write_text("""on: pull_request_target
permissions: write-all
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          ref: github.event.pull_request.head.sha
      - run: echo ${{github.event.issue.title}}
""")
    w = Workspace(tmp_path, Settings())
    w.index()
    assert {f.rule for f in ci.analyze(w).findings} == {
        "ci.untrusted-checkout",
        "ci.write",
        "ci.pin",
        "ci.interpolation",
    }


@pytest.mark.parametrize(
    "steps", [[{"uses": ""}], [{"run": []}], [{"uses": "action", "run": "ls"}], None]
)
def test_bad_steps(steps: object) -> None:
    with pytest.raises(ValueError):
        ci.validate_steps(steps)
