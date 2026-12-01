# Contributing to PMGate Quantix

Use [GitHub issues](https://github.com/jeremylongworth-source/Quantix/issues)
for bug reports and feature proposals.

Keep changes focused and include the problem, approach, expected
behavior and verification evidence.

## Development and testing

Follow the build and environment instructions in [README.md](README.md).

Run the standalone regression suite:

```powershell
$env:CALCBENCH_SMOKE_ONLY = "1"
python -B -m unittest discover -s tests -v
```

Archive-backed parity fixtures are maintained separately.
Do not describe the smoke suite as complete archive validation.

Verify exact values, rounding, invalid inputs, method provenance
and saved-record replay. Add regression tests where appropriate.
Do not use confidential production data in tests or examples.
Document user-facing changes and compatibility implications.

## Calculation methodology

Review [Calculation Methodology](docs/calculation-methodology.md)
before proposing changes to calculation methods.

Calculation changes must document:

- Formula and authoritative source references.
- Input contracts and numerical assumptions.
- Exact arithmetic and display rounding behavior.
- Boundary conditions and diagnostic classifications.
- Method versioning and historical record compatibility.
- Relevant regression tests.

Do not silently modify existing method contracts or historical
source references.

## Desktop and interoperability

Verify affected desktop workflows and keyboard interactions.

Changes affecting calculation requests must consider compatibility
with PMGate Flux and previously saved records.

## Review

Contributions are subject to maintainer review and the existing
[MIT license](LICENSE).

Do not include secrets, personal information, proprietary inputs
or third-party material you lack permission to distribute.

For vulnerabilities, follow [SECURITY.md](SECURITY.md).
See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) for participation expectations.
