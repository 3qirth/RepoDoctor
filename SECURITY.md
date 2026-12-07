# Security policy

Security fixes target the latest 0.1.x release. Please report vulnerabilities privately through [GitHub vulnerability reporting](https://github.com/3qirth/RepoDoctor/security/advisories/new). If the form is unavailable, ask [3qirth](https://github.com/3qirth) to enable private reporting in a public issue without including the details.

Include the version, operating system, affected check and a minimal synthetic example. Remove tokens, customer data, local usernames and private URLs. Do not attach real credentials even if they have expired.

## Running safely

Scan only authorized repositories. Use an isolated environment, a current Git version and a stable checkout. For untrusted projects, install the scanner outside the target tree, use `--defaults --offline` and keep third-party plugins disabled. Run under a low-privilege account with resource limits when handling large or adversarial inputs.

Scan results can contain repository names, paths and dependency information. Restrict access to reports and CI artifacts. A clean report cannot establish that a repository is safe. Revoke any exposed secret promptly.
