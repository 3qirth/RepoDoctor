import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import __version__
from .analyzers import (
    Analyzer,
    ci,
    dependencies,
    docs,
    maintenance,
    plugins,
    quality,
    secrets,
    testing,
)
from .config import Settings, load
from .models import Check, Report
from .score import POINTS, score
from .workspace import Workspace

BUILTINS = {
    module.__name__.split(".")[-1]: module.analyze
    for module in (ci, dependencies, docs, maintenance, quality, secrets, testing)
}


def scrub(value: Any) -> Any:
    if isinstance(value, str):
        return secrets.clean(value)
    if isinstance(value, dict):
        return {scrub(k): scrub(v) for k, v in value.items()}
    if isinstance(value, list):
        return [scrub(v) for v in value]
    return value


def select(policy: Settings, extra: list[str] | None) -> dict[str, Analyzer]:
    if set(policy.analyzers) - BUILTINS.keys():
        raise ValueError("Unknown analyzer. Plugins must be enabled explicitly with --plugin.")
    if any(not re.fullmatch(r"[a-z][a-z0-9_-]*", name) for name in extra or []):
        raise ValueError("Invalid plugin name.")
    custom = plugins(extra or [])
    if custom.keys() & BUILTINS.keys():
        raise ValueError("A plugin cannot replace a built-in check.")
    selected = {name: BUILTINS[name] for name in policy.analyzers}
    return selected | custom


def execute(name: str, run: Analyzer, workspace: Workspace) -> Check:
    try:
        result = Check.model_validate(scrub(run(workspace).model_dump()))
        if result.name != name or any(f.analyzer != name for f in result.findings):
            raise ValueError
    except Exception:
        result = Check(
            name=name, failed=True, unknowns=["Analyzer failed. Results unavailable."]
        )
    return result


def summarize(workspace: Workspace, checks: list[Check]) -> Report:
    findings = sorted(
        (f for c in checks for f in c.findings),
        key=lambda f: (-POINTS[f.severity], f.path or "", f.line or 0, f.rule),
    )
    return Report(
        version=__version__,
        repository=secrets.clean(workspace.root.name or "repository"),
        files=len(workspace.files),
        offline=workspace.offline,
        checks=checks,
        findings=findings,
        score=score(findings)
        if workspace.files and any(c.facts or c.findings for c in checks)
        else None,
        skipped=dict(workspace.skipped),
    )


def scan(
    root: Path,
    *,
    offline: bool = True,
    settings: Settings | None = None,
    extra: list[str] | None = None,
    progress: Callable[[str], None] | None = None,
) -> Report:
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Expected a directory.")
    policy = settings or load(root)
    selected = select(policy, extra)
    workspace = Workspace(root, policy, offline)
    workspace.index()
    checks = []
    for name, run in selected.items():
        if progress:
            progress(name)
        checks.append(execute(name, run, workspace))
    return summarize(workspace, checks)
