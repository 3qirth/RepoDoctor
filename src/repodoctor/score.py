from .models import Finding, Severity

POINTS = {Severity.low: 1, Severity.medium: 4, Severity.high: 10, Severity.critical: 20}


def score(findings: list[Finding]) -> int:
    return max(0, 100 - sum(POINTS[f.severity] for f in findings))


def fails(findings: list[Finding], threshold: Severity | None) -> bool:
    return threshold is not None and any(
        POINTS[f.severity] >= POINTS[threshold] for f in findings
    )
