import os
import shutil
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

from ..models import Check
from ..workspace import Workspace, unsafe


def git(w: Workspace, *args: str) -> str:
    binary = shutil.which("git")
    if not binary or Path(binary).resolve().is_relative_to(w.root):
        raise OSError
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(
        GIT_OPTIONAL_LOCKS="0",
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_NO_LAZY_FETCH="1",
        GIT_ALLOW_PROTOCOL="",
        GIT_TERMINAL_PROMPT="0",
    )
    output = subprocess.run(
        [
            binary,
            "--no-pager",
            "--no-replace-objects",
            "--git-dir",
            str(w.root / ".git"),
            "-c",
            "core.fsmonitor=false",
            "-c",
            "log.showSignature=false",
            *args,
        ],
        capture_output=True,
        check=True,
        env=env,
        timeout=8,
    )
    return output.stdout.decode("utf-8", "replace").strip()


def analyze(w: Workspace) -> Check:
    result = Check(name="maintenance")
    result.facts["Top-level directories"] = len({p.split("/")[0] for p in w.files if "/" in p})
    result.facts["Root files"] = sum("/" not in p for p in w.files)
    repo = w.root / ".git"
    if not repo.is_dir() or unsafe(repo):
        result.unknown("No local Git directory at scan root.")
        return result
    try:
        log = git(
            w,
            "log",
            "--no-patch",
            "--no-notes",
            "--no-show-signature",
            "--format=%ct%x09%ae",
            "-n",
            "1000",
            "HEAD",
        )
        records = [row.partition("\t") for row in log.splitlines()]
        latest = max(int(t) for t, _, _ in records)
        result.facts["Latest commit (UTC)"] = (
            datetime.fromtimestamp(latest, UTC).date().isoformat()
        )
        result.facts["Commits sampled"] = len(records)
        recent = [email for t, _, email in records if 0 <= time.time() - int(t) <= 90 * 86400]
        result.facts["Commits in last 90 days (sample)"] = len(recent)
        result.facts["Author emails in last 90 days (count)"] = len(set(filter(None, recent)))
        if git(w, "rev-parse", "--is-shallow-repository") == "true":
            result.unknown("Shallow clone. History and release tags may be incomplete.")
        elif time.time() - latest > 180 * 86400:
            result.add(
                "inactive",
                "low",
                "No commits in 180 days",
                "Users may be unsure of maintenance status.",
                "Document support status or archive the project if appropriate.",
            )
        tags = git(
            w,
            "for-each-ref",
            "--sort=-creatordate",
            "--format=%(creatordate:unix)",
            "refs/tags",
        ).splitlines()
        result.facts["Local tags"] = len(tags)
        if tags:
            result.facts["Most recent tag date"] = (
                datetime.fromtimestamp(int(tags[0]), UTC).date().isoformat()
            )
        else:
            result.unknown("No local tags for release history.")
    except (OSError, ValueError, OverflowError, subprocess.SubprocessError):
        result.unknown("Git history or tags unavailable.")
    return result
