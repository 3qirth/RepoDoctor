import os
import stat
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from pathspec import GitIgnoreSpec

from .config import Settings

SKIP = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    ".venv",
    "__pycache__",
    ".tox",
    ".ruff_cache",
    ".pytest_cache",
}
Rules = list[tuple[str, GitIgnoreSpec]]


def ignored(name: str, rules: Rules) -> bool:
    for prefix, spec in reversed(rules):
        result = spec.check_file(name[len(prefix) :])
        if result.include is not None:
            return result.include
    return False


def unsafe(path: Path) -> bool:
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


@dataclass
class Workspace:
    root: Path
    settings: Settings
    offline: bool = True
    files: list[str] = field(default_factory=list)
    skipped: Counter[str] = field(default_factory=Counter)
    _misses: set[str] = field(default_factory=set)

    def read(self, name: str) -> str | None:
        if name in self._misses:
            return None
        path = self.root / name
        reason = "unreadable"
        try:
            if (
                unsafe(path)
                or not path.is_file()
                or not path.resolve().is_relative_to(self.root)
            ):
                reason = "unsafe"
            elif path.stat().st_size > self.settings.max_file_bytes:
                reason = "oversized"
            else:
                with path.open("rb") as stream:
                    data = stream.read(self.settings.max_file_bytes + 1)
                if len(data) > self.settings.max_file_bytes:
                    reason = "oversized"
                elif b"\x00" in data:
                    reason = "binary"
                else:
                    return data.decode("utf-8-sig")
        except UnicodeDecodeError:
            reason = "non-UTF8"
        except (OSError, RuntimeError, ValueError):
            pass
        self.skipped[reason] += 1
        self._misses.add(name)
        return None

    def _rules(self, prefix: str, rules: Rules, children: list[os.DirEntry[str]]) -> Rules:
        if any(e.name == ".gitignore" for e in children):
            data = self.read(prefix + ".gitignore")
            if data:
                try:
                    rules = [*rules, (prefix, GitIgnoreSpec.from_lines(data.splitlines()))]
                except (ValueError, TypeError):
                    self.skipped["invalid ignore file"] += 1
        return rules

    def _include(
        self, entry: os.DirEntry[str], prefix: str, rules: Rules, exclude: GitIgnoreSpec
    ) -> str | None:
        if entry.name in SKIP:
            return None
        if entry.is_symlink() or unsafe(Path(entry.path)):
            self.skipped["links"] += 1
            return None
        name = prefix + entry.name + ("/" if entry.is_dir(follow_symlinks=False) else "")
        if exclude.match_file(name) or ignored(name, rules):
            return None
        return name

    def index(self) -> None:
        exclude = GitIgnoreSpec.from_lines(self.settings.exclude)
        pending: list[tuple[Path, Rules]] = [(self.root, [])]
        while pending:
            directory, rules = pending.pop()
            prefix = directory.relative_to(self.root).as_posix()
            prefix = "" if prefix == "." else prefix + "/"
            try:
                if unsafe(directory):
                    self.skipped["links"] += 1
                    continue
                with os.scandir(directory) as entries:
                    children = sorted(entries, key=lambda e: e.name)
            except OSError:
                self.skipped["unreadable"] += 1
                continue
            rules = self._rules(prefix, rules, children)
            for entry in children:
                try:
                    name = self._include(entry, prefix, rules, exclude)
                    if name is None:
                        continue
                    if name.endswith("/"):
                        pending.append((Path(entry.path), rules))
                    elif entry.is_file(follow_symlinks=False):
                        self.files.append(name)
                except OSError:
                    self.skipped["unreadable"] += 1
        self.files.sort()
