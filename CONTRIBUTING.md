# Contributing to PMGate Quantix

Use [GitHub issues](https://github.com/jeremylongworth-source/Quantix/issues) for bug reports and feature proposals. Keep changes focused and include the problem, approach, expected behavior and verification evidence.

## Development and testing

Follow the build and environment instructions in [README.md](README.md). Use the documented test prerequisites and run:

```powershell
$env:CALCBENCH_SMOKE_ONLY = "1"
python -B -m unittest discover -s tests -v
```

Verify exact values, rounding, invalid inputs, method provenance and saved-record replay. The documented smoke setting excludes archive-parity tests. Add regression tests where appropriate. Do not use confidential production data in tests or examples. Document user-facing changes and any compatibility implications.

## Review

Contributions are subject to maintainer review and the existing [MIT license](LICENSE). Do not include secrets, personal information, proprietary inputs or third-party material you lack permission to distribute. For vulnerabilities, follow [SECURITY.md](SECURITY.md). See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) for participation expectations.
