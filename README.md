# RepoDoctor

Check a repository from your terminal or a pull request. RepoDoctor looks for exposed credentials, dependency issues, missing documentation, complex Python functions, gaps in testing, risky GitHub workflows and signs of inactivity.

A scan reads the working tree without importing project code or running its tests. It works offline by default. Each finding includes a reason, a suggested fix and its cost in points.

## Quick start

Python 3.11 or newer is required. Install from a checkout in a virtual environment.

```sh
git clone https://github.com/3qirth/RepoDoctor.git
cd RepoDoctor
python -m pip install .
repodoctor scan .
repodoctor scan ../my-project --format html --output report.html
```

Open `report.html` in a browser. The report is self-contained. Search by file or rule, filter by severity and expand a finding for the fix.

![RepoDoctor dashboard for the synthetic Orchard project](docs/dashboard.png)

## Everyday use

```sh
repodoctor scan . --online
repodoctor scan . --format json
repodoctor scan . --bundle ../reports --fail-on high
repodoctor init
repodoctor config
```

Online checks send exact package names and versions to PyPI, npm and OSV. Keep private projects offline unless disclosure is acceptable. Missing coverage and unavailable services appear as unknowns.

The bundle includes HTML, JSON, Markdown and SARIF. The command writes the reports before returning exit code 1 for a matching finding. Exit code 2 means the scan encountered an error.

## Pull requests

Copy [the example workflow](examples/workflow.yml) into `.github/workflows/repodoctor.yml`. Replace `@main` with a reviewed commit SHA before using it as a required check. The action runs all built-ins with default settings, posts a job summary and keeps report artifacts for seven days.

To enable code scanning, set `upload-sarif: "true"` and grant `security-events: write` on a supported repository. Private repositories may also require `actions: read`. Keep uploads disabled for untrusted forks without the required permissions.

[CLI and configuration](docs/cli.md) · [Checks and scoring](docs/checks.md) · [Sample reports](examples/reports) · [Plugins](docs/plugins.md) · [Contributing](CONTRIBUTING.md) · [Roadmap](docs/releasing.md)

Built by [3qirth](https://github.com/3qirth) · [MIT](LICENSE)
