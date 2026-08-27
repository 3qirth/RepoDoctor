import json
from urllib.parse import quote

from .models import Report
from .score import POINTS


def as_json(report: Report) -> str:
    data = report.model_dump(mode="json", exclude={"checks": {"__all__": {"findings"}}})
    for item in data["findings"]:
        item["deduction"] = POINTS[item["severity"]]
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def sarif(report: Report) -> str:
    rules = {}
    results = []
    for f in report.findings:
        rules.setdefault(
            f.rule,
            {
                "id": f.rule,
                "shortDescription": {"text": f.rule.replace(".", " / ")},
                "properties": {"tags": [f.analyzer]},
            },
        )
        result = {
            "ruleId": f.rule,
            "level": {"low": "note", "medium": "warning", "high": "error", "critical": "error"}[
                f.severity
            ],
            "message": {"text": f.description + ". " + f.explanation + " " + f.remediation},
            "properties": {
                "severity": f.severity.value,
                "analyzer": f.analyzer,
                "deduction": POINTS[f.severity],
            },
        }
        if f.path:
            place = {"artifactLocation": {"uri": quote(f.path, safe="/")}}
            if f.line:
                place["region"] = {"startLine": f.line}
            result["locations"] = [{"physicalLocation": place}]
        results.append(result)
    run = {
        "tool": {
            "driver": {
                "name": "RepoDoctor",
                "version": report.version,
                "rules": list(rules.values()),
            }
        },
        "results": results,
        "properties": {
            "healthScore": report.score,
            "skipped": report.skipped,
            "unknowns": [u for c in report.checks for u in c.unknowns],
        },
    }
    return (
        json.dumps(
            {
                "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
                "version": "2.1.0",
                "runs": [run],
            },
            indent=2,
        )
        + "\n"
    )
