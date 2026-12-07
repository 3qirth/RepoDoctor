# Repository guide

Use the environment and commands in CONTRIBUTING.md. Put Python package code under src/repodoctor and tests under tests.

- Keep scans read-only. Never import or execute a target project's sources.
- Use the shared inventory, report model and score weights.
- Keep network checks explicit and mock remote services in tests.
- Do not include live credentials or raw matched lines in examples or errors.
- Preserve the standalone dashboard and stable rule IDs.
- Run pytest and both Ruff checks before submitting changes. Rebuild sample reports when renderers change.
