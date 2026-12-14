import json
import re
from pathlib import PurePosixPath
from xml.etree.ElementTree import ParseError

from defusedxml.ElementTree import fromstring

from ..models import Check
from ..workspace import Workspace


def coverage(path: str, body: str) -> float:
    if path.endswith(".json"):
        value = json.loads(body)["totals"]["percent_covered"]
        if type(value) not in (int, float):
            raise ValueError
    else:
        root = fromstring(body, forbid_dtd=True)
        if root.tag != "coverage":
            raise ValueError
        value = float(root.attrib["line-rate"]) * 100
    if not 0 <= value <= 100:
        raise ValueError
    return round(value, 2)


def detect_frameworks(w: Workspace, path: str) -> set[str]:
    frameworks = set()
    if path.endswith("_test.go"):
        frameworks.add("Go testing")
    text = w.read(path) or ""
    for framework in ("pytest", "unittest", "vitest", "jest", "mocha"):
        if re.search(rf"\b{framework}\b", text):
            frameworks.add(framework)
    return frameworks


def record_coverage(w: Workspace, path: str, result: Check) -> None:
    body = w.read(path)
    try:
        result.facts[path] = f"{coverage(path, body or '')}%"
    except (KeyError, ValueError, TypeError, ParseError, RecursionError, OverflowError):
        result.unknown(f"Cannot verify coverage in {path}.")


def analyze(w: Workspace) -> Check:
    result = Check(name="testing")
    frameworks = set()
    files = 0
    directories = set()
    for path in w.files:
        p = PurePosixPath(path)
        directories.update(set(p.parts[:-1]) & {"tests", "test", "__tests__", "spec"})
        if p.name in {"coverage.xml", "cobertura.xml", "coverage.json"}:
            record_coverage(w, path, result)
        if not re.search(
            r"(^test_.+\.py$|_test\.(py|go)$|\.(test|spec)\.[cm]?[jt]sx?$|^tests\.py$)", p.name
        ):
            continue
        files += 1
        frameworks.update(detect_frameworks(w, path))
    if not result.facts:
        result.unknown("No readable coverage report.")
    if not directories:
        result.add(
            "directory",
            "low",
            "No dedicated test directory",
            "Tests can be difficult to locate.",
            "Document colocated tests or group them under tests/.",
        )
    if not files:
        result.add(
            "files",
            "medium",
            "No recognized test files",
            "Regression checks could not be located by convention.",
            "Add a smoke test or use a supported naming convention.",
        )
    if not frameworks:
        result.unknown("Test framework not detected.")
    result.facts["Test files"] = files
    result.facts["Frameworks"] = ", ".join(sorted(frameworks)) or "Unknown"
    return result
