import json
import re
import tomllib
from collections.abc import Iterator
from pathlib import PurePosixPath
from typing import NamedTuple

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version

from ..models import Check
from ..workspace import Workspace
from .secrets import TOKENS


class Pin(NamedTuple):
    ecosystem: str
    name: str
    version: str


def python_pin(raw: str) -> Pin | None:
    if not isinstance(raw, str):
        raise ValueError
    req = Requirement(raw)
    for spec in req.specifier:
        if spec.operator == "==" and "*" not in spec.version:
            return Pin("PyPI", canonicalize_name(req.name), str(Version(spec.version)))
    return None


def npm_pins(text: str) -> Iterator[Pin | None]:
    data = json.loads(text)
    for group in ("dependencies", "devDependencies", "optionalDependencies"):
        for package, version in data.get(group, {}).items():
            if (
                re.fullmatch(r"(?:@[a-z0-9._-]+/)?[a-z0-9][a-z0-9._-]*", package)
                and isinstance(version, str)
                and re.fullmatch(r"\d+\.\d+\.\d+", version)
            ):
                yield Pin("npm", package, version)
            else:
                yield None


def pins(name: str, text: str) -> Iterator[Pin | None]:
    if name == "package.json":
        yield from npm_pins(text)
    elif name == "pyproject.toml":
        project = tomllib.loads(text).get("project", {})
        for group in (
            project.get("dependencies", []),
            *project.get("optional-dependencies", {}).values(),
        ):
            if not isinstance(group, list):
                raise ValueError
            for raw in group:
                yield python_pin(raw)
    else:
        for line in text.splitlines():
            raw = line.split("#", 1)[0].strip()
            if raw:
                try:
                    yield python_pin(raw)
                except ValueError:
                    yield None


def read_pins(name: str, path: str, text: str, check: Check, found: dict[Pin, str]) -> int:
    unsupported = 0
    try:
        for pin in pins(name, text):
            if (
                pin is None
                or len(pin.name) > 214
                or len(pin.version) > 128
                or TOKENS.search(pin.name)
            ):
                unsupported += 1
            else:
                found.setdefault(pin, path)
    except (ValueError, TypeError, AttributeError, RecursionError):
        check.unknown(f"Invalid manifest: {path}.")
    return unsupported


def collect(w: Workspace, check: Check) -> dict[Pin, str]:
    found: dict[Pin, str] = {}
    count = 0
    unsupported = 0
    for path in w.files:
        name = PurePosixPath(path).name
        if name not in ("package.json", "pyproject.toml") and not re.fullmatch(
            r"requirements[\w.-]*\.txt", name
        ):
            continue
        count += 1
        text = w.read(path)
        if text is None:
            check.unknown(f"Cannot read {path}.")
            continue
        unsupported += read_pins(name, path, text, check, found)
    if unsupported:
        check.unknown(f"{unsupported} unpinned or unsupported declarations.")
    if not count:
        check.unknown("No supported Python or npm manifests.")
    check.facts.update({"Manifests": count, "Distinct pins": len(found)})
    return found
