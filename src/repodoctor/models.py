from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Severity(StrEnum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid")
    analyzer: str = Field(pattern=r"^[a-z][a-z0-9_-]*$")
    rule: str = Field(pattern=r"^[a-z][a-z0-9_.-]*$")
    severity: Severity
    description: str = Field(min_length=1)
    explanation: str = Field(min_length=1)
    remediation: str = Field(min_length=1)
    path: str | None = None
    line: int | None = Field(default=None, ge=1)


class Check(BaseModel):
    failed: bool = False
    name: str = Field(pattern=r"^[a-z][a-z0-9_-]*$")
    findings: list[Finding] = Field(default_factory=list)
    facts: dict[str, str | int | float] = Field(default_factory=dict)
    unknowns: list[str] = Field(default_factory=list)

    def unknown(self, reason: str) -> None:
        if reason not in self.unknowns and len(self.unknowns) < 20:
            self.unknowns.append(reason)

    def add(
        self,
        rule: str,
        severity: str,
        description: str,
        explanation: str,
        remediation: str,
        path: str | None = None,
        line: int | None = None,
    ) -> None:
        self.findings.append(
            Finding.model_validate(
                dict(
                    analyzer=self.name,
                    rule=f"{self.name}.{rule}",
                    severity=severity,
                    description=description,
                    explanation=explanation,
                    remediation=remediation,
                    path=path,
                    line=line,
                )
            )
        )


class Report(BaseModel):
    schema_version: Literal[1] = 1
    version: str
    repository: str
    files: int
    offline: bool
    checks: list[Check]
    findings: list[Finding]
    score: int | None
    skipped: dict[str, int]
