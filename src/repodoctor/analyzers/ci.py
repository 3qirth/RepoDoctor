import re
from typing import Any

import yaml

from ..models import Check
from ..workspace import Workspace


class WorkflowLoader(yaml.BaseLoader):
    def compose_node(self, parent: Any, index: Any) -> Any:
        if self.check_event(yaml.AliasEvent):
            raise ValueError
        return super().compose_node(parent, index)

    def construct_mapping(self, node: Any, deep: bool = False) -> dict:
        data = super().construct_mapping(node, deep=deep)
        if len(data) != len(node.value):
            raise ValueError
        return data


def permissions(check: Check, path: str, job: dict) -> None:
    rights = job.get("permissions")
    if rights == "write-all" or (
        isinstance(rights, dict) and rights.get("contents") == "write"
    ):
        check.add(
            "write",
            "medium",
            "Workflow grants broad write access",
            "A compromised step can modify the repository.",
            "Use contents: read by default and grant writes only to trusted jobs.",
            path,
        )


def inspect_step(check: Check, path: str, step: dict, privileged: bool) -> None:
    uses = step.get("uses", "")
    if (
        uses
        and not uses.startswith(("./", "docker://"))
        and not re.search(r"@[a-fA-F0-9]{40}$", uses)
    ):
        check.add(
            "pin",
            "low",
            "Action uses a mutable reference",
            "A tag or branch can point to new code without review.",
            "Pin the action to a reviewed commit SHA.",
            path,
        )
    if privileged and uses.startswith("actions/checkout@"):
        options = step.get("with", {})
        if not isinstance(options, dict):
            raise ValueError
        if "pull_request.head" in str(options.get("ref", "")):
            check.add(
                "untrusted-checkout",
                "critical",
                "PR code checked out in a privileged workflow",
                "Unreviewed changes may run with repository privileges.",
                "Use pull_request for untrusted code and isolate privileged jobs.",
                path,
            )
    if re.search(
        r"\$\{\{\s*github\.event\.(pull_request|issue|comment)\.(title|body)",
        step.get("run", ""),
    ):
        check.add(
            "interpolation",
            "high",
            "Untrusted event text interpolated into shell",
            "Event text can change shell syntax.",
            "Pass the value through env and quote the variable.",
            path,
        )


def validate_steps(steps: object) -> list[dict]:
    if not isinstance(steps, list) or not steps:
        raise ValueError
    for step in steps:
        if not isinstance(step, dict) or ("uses" in step) == ("run" in step):
            raise ValueError
        command = step.get("uses", step.get("run"))
        if not isinstance(command, str) or not command.strip():
            raise ValueError
    return steps


def inspect_job(check: Check, path: str, job: dict, privileged: bool) -> None:
    permissions(check, path, job)
    steps = [job] if "uses" in job else job.get("steps")
    for step in validate_steps(steps):
        inspect_step(check, path, step, privileged)


def parse_workflow(body: str) -> dict:
    data = yaml.load(body, Loader=WorkflowLoader)
    if (
        not isinstance(data, dict)
        or not data.get("on")
        or not isinstance(data.get("jobs"), dict)
        or not data["jobs"]
    ):
        raise ValueError
    return data


def inspect(check: Check, path: str, body: str) -> None:
    data = parse_workflow(body)
    if "permissions" not in data:
        check.add(
            "permissions",
            "low",
            "Workflow inherits token permissions",
            "Repository defaults can change.",
            "Declare permissions at workflow or job level.",
            path,
        )
    permissions(check, path, data)
    triggers = data["on"]
    if not isinstance(triggers, (str, dict, list)):
        raise ValueError
    for job in data["jobs"].values():
        if not isinstance(job, dict) or ("uses" not in job and "runs-on" not in job):
            raise ValueError
        inspect_job(check, path, job, "pull_request_target" in triggers)


def analyze(w: Workspace) -> Check:
    result = Check(name="ci")
    paths = [p for p in w.files if re.fullmatch(r"\.github/workflows/[^/]+\.ya?ml", p)]
    result.facts["Workflows"] = len(paths)
    if not paths:
        result.add(
            "missing",
            "low",
            "No GitHub Actions workflows",
            "Automated checks may run elsewhere.",
            "Add a pull request workflow or document your CI provider.",
        )
    for path in paths:
        text = w.read(path)
        if text is None:
            result.unknown(f"Cannot read {path}.")
            continue
        try:
            inspect(result, path, text)
        except (ValueError, yaml.YAMLError, RecursionError, TypeError):
            result.unknown(f"Workflow validation incomplete for {path}.")
            result.add(
                "invalid",
                "medium",
                "Invalid or unsupported workflow structure",
                "Jobs cannot be verified reliably.",
                "Check YAML, triggers, job runners and steps. Expand aliases before scanning.",
                path,
            )
    return result
