from ..models import Check
from ..workspace import Workspace

DOCUMENTS = {
    "readme": (
        ("readme",),
        "README",
        "New users need a clear entry point.",
        "Add installation steps and a working example.",
    ),
    "license": (
        ("license", "licence", "copying"),
        "License",
        "Reuse rights are unclear without a license.",
        "Choose a license and add its full text at the root.",
    ),
    "contributing": (
        ("contributing",),
        "Contributing guide",
        "Contributors need setup and review instructions.",
        "Document the local test command and pull request process.",
    ),
    "security": (
        ("security",),
        "Security policy",
        "A private disclosure route helps avoid public leaks.",
        "Describe supported versions and a private reporting channel.",
    ),
}


def locate(files: dict[str, str], key: str, names: tuple[str, ...]) -> list[str]:
    dirs = ("",) if key == "license" else ("", ".github/", "docs/")
    candidates = [
        files[d + n + ext]
        for d in dirs
        for n in names
        for ext in (".md", ".rst", ".txt", "", ".adoc")
        if d + n + ext in files
    ]
    return candidates


def analyze(w: Workspace) -> Check:
    result = Check(name="docs")
    files = {p.lower(): p for p in w.files}
    for key, (names, label, why, fix) in DOCUMENTS.items():
        candidates = locate(files, key, names)
        if not candidates:
            result.add(
                "missing-" + key,
                "medium" if key in {"readme", "license"} else "low",
                f"{label} missing",
                why,
                fix,
            )
            continue
        path = candidates[0]
        body = w.read(path)
        if body is None:
            result.unknown(f"Could not read {label}.")
        elif not body.strip():
            result.add("empty-" + key, "low", f"{label} is empty", why, fix, path)
        else:
            result.facts[label] = path
    return result
