# Release procedure

1. Set the version in pyproject.toml and update CHANGELOG.md. Run the tests and Ruff checks in CONTRIBUTING.md. Regenerate the examples and review their diff.
2. Build in a clean checkout and install the wheel in a separate environment. Run the CLI from outside the checkout.
3. Push the reviewed commit to the main branch and wait for CI across all platforms.
4. Verify that the distribution name is available to your PyPI account. Add a pending or existing trusted publisher on PyPI for owner `3qirth`, repository `RepoDoctor`, workflow `release.yml` and environment `pypi`. Create the corresponding GitHub environment and configure reviewer protection where available.
5. Create a GitHub release with a tag matching the version, such as `v0.1.0`. Publishing that release starts the build and OIDC publication workflow. Approve the environment only after checking the artifacts. Verify the PyPI page and install the published version in a clean environment.

```sh
python -m build
python -m twine check --strict dist/*
python -m venv ../wheel-check
../wheel-check/bin/python -m pip install dist/*.whl
../wheel-check/bin/repodoctor --version
```

If the name has been claimed, stop and choose a distinct distribution name. Update the distribution lookup, URLs and installation examples before building again. PyPI does not allow replacement of a published file. For a broken release, yank it and publish a new patch version.

## Next releases

- **0.1.x** — refine false positives from real-world manifests and add more Windows path fixtures.
- **0.2** — add lockfile support, beginning with npm package-lock v3, and distinguish direct from transitive advisories.
- **Later** — compare against a saved JSON baseline so teams can gate only new regressions. Evaluate additional language parsers separately.
