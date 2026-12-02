# Adding an analyzer

An analyzer receives one `Workspace` and returns a `Check`. A plugin runs with the scanner's privileges. Install only reviewed code in the scanner environment. RepoDoctor never imports plugins from a repository policy.

For a small independent plugin, put this module in `src/notice_check/__init__.py`.

```python
from repodoctor.models import Check
from repodoctor.workspace import Workspace


def analyze(workspace: Workspace) -> Check:
    result = Check(name="notice")
    result.facts["Root notices"] = int("NOTICE" in workspace.files)
    if "NOTICE" not in workspace.files:
        result.add(
            "missing",
            "low",
            "No root NOTICE file",
            "This organization tracks third-party attributions in NOTICE.",
            "Review license obligations and add required notices.",
        )
    return result
```

In the plugin's `pyproject.toml`, register the callable.

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "notice-check"
version = "0.1.0"
dependencies = ["repodoctor>=0.1,<0.2"]
requires-python = ">=3.11"

[project.entry-points."repodoctor.analyzers"]
notice = "notice_check:analyze"
```

With RepoDoctor installed in your virtual environment, run `python -m pip install .` from the plugin directory. Use `repodoctor scan ../project --plugin notice`. Names must be lowercase, start with a letter and contain only letters, digits, underscores and hyphens. Names must be unique.

Use `workspace.files` for relative paths and `workspace.read(path)` for bounded UTF-8 reads. Treat `None` as unknown. Report incomplete evidence through `result.unknown(reason)`. Pass a relative path and one-based line number as the last two arguments of `add` when available.

Keep output deterministic. Avoid raw source, personal data and secret values in all fields. Respect `workspace.offline`. Do not execute repository code, write into the checkout or change shared workspace state. Test with synthetic inputs and a failing dependency.
