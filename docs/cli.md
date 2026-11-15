# Command line

Run `repodoctor --version` to identify the installed distribution. Each command accepts `--help`. A missing path means the current directory.

```sh
repodoctor scan .
repodoctor scan ./project --offline --pager
repodoctor scan ./project --format json
repodoctor scan . --format html --output report.html
repodoctor scan . --format markdown --output summary.md
repodoctor scan . --format sarif --output results.sarif
repodoctor scan . --bundle ../audit --fail-on high
```

`--format` (or `-f`) selects terminal, json, html, markdown or sarif. `--output` (or `-o`) creates a new UTF-8 file. Choose an existing parent directory. With no destination, the report goes to stdout. Progress appears on interactive stderr only. `--pager` uses your configured terminal pager.

`--bundle` creates one directory with `report.json`, `report.md`, `report.html` and `report.sarif`. Use it without other output options. Put reports outside the tree so the next scan does not analyze previous results. Existing destinations are never overwritten.

## Policy

```sh
repodoctor init ./project
repodoctor config ./project
```

`init` creates [this policy](../examples/repodoctor.toml) at the root as `.repodoctor.toml`. `config` prints effective settings as JSON. The generated example uses a high threshold and excludes vendor and generated directories. Without a file, every built-in runs, the extra exclusion list is empty and no severity fails the command.

- `analyzers` lists distinct built-in names. List only the checks you want.
- `exclude` accepts Git-style patterns relative to the scan root.
- `max_file_bytes` defaults to 1 MiB and accepts 1 KiB through 8 MiB.
- `complexity` sets the Python branch limit, 1–100, default 10.
- `fail_on` accepts low, medium, high or critical. `--fail-on` overrides it. `--defaults` ignores repository settings. Git ignore files still apply.
- `--plugin NAME` adds a trusted installed analyzer. Repeat for multiple plugins.

## Network and exit status

Scans default to `--offline`. `--online` sends exact dependency names and versions to public services. Avoid it for private packages. The setting is CLI-only. Network failures appear under unknowns. Review those before relying on a result.

| Exit | Meaning |
| --- | --- |
| 0 | Scan finished without crossing the selected threshold |
| 1 | At least one finding met or exceeded the threshold |
| 2 | Invalid input, output failure or an analyzer failed |

Findings are written before the severity decision. Automation that requires complete evidence should also inspect `checks[].unknowns` and `skipped` in JSON. Schema version 1 includes findings, check facts and a nullable score. SARIF emits one result per finding. Locations are relative to the scan root. Repository-wide findings have no file location.
