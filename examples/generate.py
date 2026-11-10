from pathlib import Path
from tempfile import TemporaryDirectory

from repodoctor.cli import Format, render
from repodoctor.engine import scan

FILES = {
    "README.md": "# Orchard\n\nTrack harvests by plot.\n",
    "requirements.txt": "packaging==24.1\n",
    "orchard/settings.py": 'PASSWORD = "' + "demo-" + "z" * 16 + '"\n',
    "orchard/harvest.py": "def count(baskets):\n    try:\n        return sum(baskets)\n    except:\n        return 0\n",
    "tests/test_harvest.py": "import pytest\nfrom orchard.harvest import count\n\ndef test_empty():\n    assert count([]) == 0\n",
    ".github/workflows/test.yml": "on: push\npermissions: read-all\njobs:\n  tests:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - run: python -m pytest\n",
}


def generate() -> None:
    output = Path(__file__).parent / "reports"
    output.mkdir(exist_ok=True)
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "orchard"
        for name, body in FILES.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")
        report = scan(root)
        for fmt, ext in [
            (Format.terminal, "txt"),
            (Format.html, "html"),
            (Format.markdown, "md"),
            (Format.json, "json"),
            (Format.sarif, "sarif"),
        ]:
            (output / f"report.{ext}").write_text(
                render(report, fmt), encoding="utf-8", newline="\n"
            )


if __name__ == "__main__":
    generate()
