# Security policy

## Supported versions

No formal security support window or backport commitment is published.

Report reproducible issues against the current default branch and
include the affected version or commit. Do not infer security
support from the presence of a downloadable build.

## Reporting vulnerabilities

Use the repository's
[Security tab](https://github.com/jeremylongworth-source/Quantix/security)
and private vulnerability reporting if available.

If private reporting is unavailable, open a minimal public issue
requesting a private reporting channel, with no vulnerability
details, credentials or sensitive data.

Await maintainer guidance before sharing sensitive material.
No response-time guarantee is established.

## Product-specific risks

Treat imported requests, saved calculation records, clipboard paths,
upstream lineage files and external runtime selections as untrusted
until reviewed.

Potential security concerns include:

- Malformed or unexpectedly large imported files.
- Calculation record verification bypasses.
- Misleading calculation or verification status.
- Method provenance substitution.
- Unauthorized disclosure of sensitive calculation inputs.
- Unsafe handling of local file paths or runtime dependencies.

Record SHA-256 digests are not digital signatures.
Successful replay does not establish author identity or factual
input accuracy.

Use only systems and data you are authorized to test.
Never attach confidential production calculations to public issues.

Check exact fractions, display values, provenance and replay results.
A reproducible calculation does not establish that its method or
inputs are appropriate for a business decision.

Once a private reporting channel is established, a security report
should include a sanitized reproduction, impact and affected version.
