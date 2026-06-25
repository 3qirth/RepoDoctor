import re

from ..models import Check
from ..workspace import Workspace

TOKENS = re.compile(
    r"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|AKIA[A-Z0-9]{16}|sk_live_[A-Za-z0-9]{16,}|AIza[A-Za-z0-9_-]{35}|xox[baprs]-[A-Za-z0-9-]{15,})"
)
PRIVATE = re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----")
ASSIGNMENT = re.compile(
    r"""(?i)\b(?:[a-z0-9]+[_-])*(?:api[_-]?key|password|token|secret|access[_-]?key)["']?\s*[:=]\s*["']?([^\s"'#;,<>$}{]{10,})"""
)
CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069\ud800-\udfff]")


def clean(text: str) -> str:
    return CONTROL.sub("?", ASSIGNMENT.sub("[redacted]", TOKENS.sub("[redacted]", text)))


def classify(line: str) -> str | None:
    if PRIVATE.search(line):
        return "private-key"
    if TOKENS.search(line):
        return "provider-token"
    match = ASSIGNMENT.search(line)
    if match and not match[1].lower().startswith(
        (
            "example",
            "placeholder",
            "changeme",
            "os.getenv",
            "os.environ",
            "process.env",
            "your_",
            "getenv(",
            "redacted",
        )
    ):
        return "credential"
    return None


def analyze(w: Workspace) -> Check:
    result = Check(name="secrets")
    count = 0
    for path in w.files:
        body = w.read(path)
        if body is None:
            continue
        count += 1
        for line_no, line in enumerate(body.splitlines(), 1):
            if kind := classify(line):
                result.add(
                    kind,
                    "high" if kind == "credential" else "critical",
                    "Possible " + kind.replace("-", " ") + " (redacted)",
                    "Anyone with access to this file could copy a live credential.",
                    "Verify privately. Revoke exposed credentials, rotate them and use a secret store.",
                    clean(path),
                    line_no,
                )
    result.facts["Text files inspected"] = count
    return result
