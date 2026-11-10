## RepoDoctor · orchard

**Health 82/100** · 6 files · 7 checks

0 critical · 1 high · 1 medium · 4 low

### HIGH · Possible credential \(redacted\) (−10)

orchard/settings\.py:1 · secrets\.credential

Anyone with access to this file could copy a live credential\.

**Next step** — Verify privately\. Revoke exposed credentials, rotate them and use a secret store\.

### MEDIUM · License missing (−4)

Repository · docs\.missing\-license

Reuse rights are unclear without a license\.

**Next step** — Choose a license and add its full text at the root\.

### LOW · Contributing guide missing (−1)

Repository · docs\.missing\-contributing

Contributors need setup and review instructions\.

**Next step** — Document the local test command and pull request process\.

### LOW · Security policy missing (−1)

Repository · docs\.missing\-security

A private disclosure route helps avoid public leaks\.

**Next step** — Describe supported versions and a private reporting channel\.

### LOW · Action uses a mutable reference (−1)

\.github/workflows/test\.yml · ci\.pin

A tag or branch can point to new code without review\.

**Next step** — Pin the action to a reviewed commit SHA\.

### LOW · Bare exception handler (−1)

orchard/harvest\.py:4 · quality\.bare\-except

This can intercept shutdown signals\.

**Next step** — Catch specific exceptions and preserve context\.

### Observations

- secrets · Text files inspected — 6
- dependencies · Manifests — 1
- dependencies · Distinct pins — 1
- docs · README — README\.md
- quality · Python files — 3
- quality · Functions — 2
- testing · Test files — 1
- testing · Frameworks — pytest
- ci · Workflows — 1
- maintenance · Top\-level directories — 3
- maintenance · Root files — 2

### Scan limits

- dependencies: Offline\. Registry versions and vulnerabilities unknown\.
- testing: No readable coverage report\.
- maintenance: No local Git directory at scan root\.
