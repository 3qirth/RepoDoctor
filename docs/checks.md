# What a scan measures

Each finding costs points. Start at 100, sum the deductions and stop at zero. An empty inventory or a run with no evidence returns a null score. Unknown observations and skipped files do not cost points. Review them alongside the score. Enabling different checks changes what the score measures.

| Severity | Points per finding | Examples |
| --- | ---: | --- |
| Critical | 20 | Provider token, private key header, privileged checkout of a pull request head |
| High | 10 | Literal credential candidate, OSV match, direct event interpolation in a shell |
| Medium | 4 | Missing license or README, complex function, broad write permissions, missing tests |
| Low | 1 | Floating action ref, missing community file, newer package version |

Every occurrence counts, including repeats. A high finding, a medium finding and four low findings leave 82 points. Each JSON finding records its own deduction. Severity thresholds apply to individual findings regardless of the total.

## Checks

**secrets** reads current UTF-8 text files for provider-shaped tokens, PEM private key headers and common assignments of at least ten characters. Findings contain the rule and location. Matched lines and values are discarded. There is no credential verification or history search. Patterns can miss custom formats and report examples. Rotate exposed credentials before editing files.

**dependencies** reads `requirements*.txt`, PEP 621 dependencies and optional dependencies, plus npm dependencies, devDependencies and optionalDependencies. Only exact Python `==` pins and simple npm `x.y.z` pins qualify. The first path for each distinct pin is reported. The scanner does not resolve ranges, markers, constraints, lockfiles, transitive graphs or installed environments. In online mode, the first 50 sorted pins are compared with the current PyPI or npm release and checked through the OSV batch endpoint. Each advisory match is a high-priority review item. No reachability, exploitability or compatibility conclusion is implied. A failed request, partial response or response over 8 MiB yields unknowns.

**docs** looks for a README, CONTRIBUTING and SECURITY at the root, under docs or under .github. It accepts LICENSE, LICENCE or COPYING at the root. A nonempty document establishes presence only.

**quality** parses Python with the running interpreter. Function complexity starts at one. Branches, loops, exception handlers, conditional expressions, match cases, comprehension loops and filters, and additional Boolean operands each add one. Nested definitions are independent. Identical function bodies of at least four top-level statements are compared using AST hashes. A bare except and functions over 80 lines also generate findings.

**testing** recognizes common Python, Go and JS/TS test filenames and looks for framework names. It reads percent_covered from coverage.py JSON and line-rate from Cobertura XML. The results are kept separate. Reports can be stale. Missing or invalid coverage stays unknown, and a real zero is preserved.

**ci** checks GitHub Actions trigger, jobs, runners, steps and reusable workflow structure. It flags mutable external action refs, inherited or broad write permissions, selected event expressions and privileged checkouts. YAML aliases and duplicate keys are unsupported. This is a static subset of workflow validation.

**maintenance** counts root files and directories and uses Git to inspect up to 1,000 commits from HEAD. It counts distinct author emails in the last 90 days without printing addresses. A gap over 180 days in a full clone raises a low finding. Local tag counts and dates are proxies for release history. Hosted releases, linked worktrees and missing history are not inferred.

## File selection

Root and nested .gitignore patterns apply even to tracked files. Config exclusions take precedence. RepoDoctor skips symbolic links, Windows reparse points, special files, VCS metadata, node_modules, .venv, .tox and common tool caches. The inventory includes regular files before text decoding and size checks. Skipped counts reflect attempted reads. Use a stable checkout so files cannot change during inspection.
