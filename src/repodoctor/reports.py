import html
import re
from collections import Counter

from rich.console import Console
from rich.table import Table
from rich.text import Text

from .models import Finding, Report, Severity
from .score import POINTS

COLORS = {"critical": "bold red", "high": "red", "medium": "yellow", "low": "cyan"}


def location(f: Finding) -> str:
    return (f.path or "Repository") + (f":{f.line}" if f.line else "")


def grade(report: Report) -> str:
    return "Unknown" if report.score is None else f"{report.score}/100"


def notes(report: Report) -> list[str]:
    lines = [f"{c.name}: {reason}" for c in report.checks for reason in c.unknowns]
    if report.skipped:
        lines.append(
            "Skipped: " + ", ".join(f"{key} ({n})" for key, n in report.skipped.items())
        )
    return lines


def terminal(report: Report, console: Console) -> None:
    console.print(
        Text(f"RepoDoctor  /  {report.repository}    {grade(report)}", style="bold cyan")
    )
    console.print(
        f"{report.files} files · {len(report.checks)} checks · {len(report.findings)} findings"
    )
    table = Table("Severity", "Location", "Finding and next step", expand=True)
    for f in report.findings:
        table.add_row(
            Text(f"{f.severity} −{POINTS[f.severity]}", style=COLORS[f.severity]),
            Text(location(f)),
            Text.assemble(
                (f.description, "bold"),
                "\n" + f.explanation + "\n",
                (f.remediation, "green"),
                "\n" + f.rule,
            ),
        )
    if report.findings:
        console.print(table)
    for c in report.checks:
        if c.facts:
            console.print(
                Text(c.name + " · " + " · ".join(f"{k}: {v}" for k, v in c.facts.items()))
            )
    for line in notes(report):
        console.print(Text(line, style="yellow"))


def escape(text: str) -> str:
    return (
        re.sub(r"([\\\[\]()*_~|>#+.!-])", r"\\\1", html.escape(text))
        .replace("@", "&#64;")
        .replace(chr(96), "&#96;")
    )


def markdown(report: Report) -> str:
    counts = Counter(f.severity for f in report.findings)
    lines = [
        f"## RepoDoctor · {escape(report.repository)}",
        "",
        f"**Health {grade(report)}** · {report.files} files · {len(report.checks)} checks",
        "",
        " · ".join(f"{counts[level]} {level}" for level in reversed(Severity)),
    ]
    for f in report.findings:
        lines.extend(
            [
                "",
                f"### {f.severity.upper()} · {escape(f.description)} (−{POINTS[f.severity]})",
                "",
                f"{escape(location(f))} · {escape(f.rule)}",
                "",
                escape(f.explanation),
                "",
                "**Next step** — " + escape(f.remediation),
            ]
        )
    lines.extend(["", "### Observations", ""])
    for c in report.checks:
        lines.extend(
            f"- {escape(c.name)} · {escape(k)} — {escape(str(v))}" for k, v in c.facts.items()
        )
    if notes(report):
        lines.extend(["", "### Scan limits", "", *["- " + escape(n) for n in notes(report)]])
    return "\n".join(lines) + "\n"
