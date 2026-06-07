from pathlib import Path

import pytest

from repodoctor.config import Settings
from repodoctor.workspace import Workspace


def test_inventory(tmp_path: Path) -> None:
    for file in (
        "top.log",
        "lib/app.log",
        "lib/app.py",
        "lib/drop.py",
        "lib/nested/b.py",
        "vendor/code",
        "node_modules/dep",
    ):
        p = tmp_path / file
        p.parent.mkdir(parents=True, exist_ok=True)
        p.touch()
    (tmp_path / ".gitignore").write_text("*.log\n")
    (tmp_path / "lib/.gitignore").write_text("!app.log\ndrop.py\nnested/\n")
    w = Workspace(tmp_path, Settings(exclude=["vendor/"]))
    w.index()
    assert w.files == [".gitignore", "lib/.gitignore", "lib/app.log", "lib/app.py"]


def test_read_limits(tmp_path: Path) -> None:
    w = Workspace(tmp_path, Settings(max_file_bytes=1024))
    for file, data in [("binary", b"\x00"), ("big", b"x" * 1025), ("bad", b"\xff")]:
        (tmp_path / file).write_bytes(data)
        assert w.read(file) is w.read(file) is None
    assert w.skipped == {"oversized": 1, "binary": 1, "non-UTF8": 1}


def test_links(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    target = tmp_path / "outside"
    target.write_text("outside")
    try:
        (root / "loop").symlink_to(root, target_is_directory=True)
        (root / "key").symlink_to(target)
    except OSError:
        pytest.skip("symlinks unavailable")
    w = Workspace(root, Settings())
    w.index()
    assert w.files == []
    assert w.read("key") is None
    assert w.read("../outside") is None
