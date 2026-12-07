# Contributing

Open an issue for a new check or a change to the scoring rules. A small synthetic repository and the expected finding make a useful starting point. For a bug with a clear fix, a pull request with a regression test is welcome.

## Local setup

```sh
git clone https://github.com/3qirth/RepoDoctor.git
cd RepoDoctor
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest --cov=repodoctor
ruff check .
ruff format --check .
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. Use Python 3.11 or newer.

## Code layout

`workspace.py` owns file selection and read limits. `engine.py` dispatches independent checks. `models.py` defines their interface. `score.py` holds deductions and severity ordering. Renderers share the same report. The CLI handles output and exit status.

Keep rules small and explain the evidence and fix in each finding. A change to a report format should include an assertion for the rendered result. Use synthetic values and mock network calls. Run `python examples/generate.py` after a report change and inspect the resulting diff. See the [analyzer guide](docs/plugins.md) and [release procedure](docs/releasing.md).

The first 52 commits document the steps used to build 0.1.0. Their author and committer dates were assigned retrospectively to illustrate the sequence. They do not represent seven months of development.
