# PMGate Quantix

![PMGate Quantix. Calculations you can reproduce. Exact results, explicit methods and verifiable records.](assets/branding/quantix/promotion/quantix-readme-1280x320.png)

Run reproducible calculations and save records that can be replayed. Each record includes exact fractions, display values, and method provenance.

## Application overview

PMGate Quantix is an open-source desktop application for
reproducible calculations, transparent methodology and
verifiable calculation records.

**Windows | Python 3.11+ | .NET 10 | MIT License**

![Quantix displaying a verified unit conversion with exact results, method version, source reference and record SHA-256.](assets/branding/quantix/screenshots/01-verified-unit-conversion.png)

## Core capabilities

- Perform calculations using exact rational arithmetic.
- Preserve original inputs, normalized values and results.
- Record calculation method versions and source references.
- Save and replay deterministic calculation records.
- Detect modified records and reject verification mismatches.
- Preserve diagnostic records for invalid calculations.
- Import validated inventory calculation requests from PMGate Flux.
- Verify supported historical calculation method versions.

## Supported calculation methods

| Method | Application |
|---|---|
| Unit conversion | Compatible measurement quantities and temperature conversions |
| Inventory reorder point | Lead-time demand and safety stock |
| Material yield | Manufacturing mass yield |
| Overall equipment effectiveness (OEE) | Availability, performance and quality |
| Simple return on investment (ROI) | Undiscounted investment return |
| Constant-savings payback | Investment recovery period |

See the [Calculation Methodology](docs/calculation-methodology.md)
for formulas, numerical policies, source references, method
versions, assumptions and limitations.

## Application workflow

1. **Select or import:** Choose a method or import a calculation request.
2. **Calculate:** Produce exact and displayed results with provenance.
3. **Save:** Preserve the calculation as a structured JSON record.
4. **Verify:** Replay the saved record and detect inconsistencies.

## PMGate ecosystem integration

Quantix operates independently and supports calculation request
handoffs from [PMGate Flux](https://github.com/jeremylongworth-source/Flux).

Flux maps and validates source data, separates quarantined records
and exports accepted inventory calculation requests.

Quantix imports those requests, performs the calculation and
produces a reproducible record.

![Quantix calculating a 17-item inventory reorder point from a Flux request.](assets/branding/quantix/screenshots/02-flux-reorder-point.png)

Calculation records and their associated lineage artifacts can
be retained together for evidence preparation and review.

## Application screenshots

- [Verified unit conversion](assets/branding/quantix/screenshots/01-verified-unit-conversion.png)
- [Flux inventory reorder point](assets/branding/quantix/screenshots/02-flux-reorder-point.png)
- [Material yield](assets/branding/quantix/screenshots/03-material-yield.png)
- [Overall equipment effectiveness](assets/branding/quantix/screenshots/04-overall-equipment-effectiveness.png)
- [Modified record rejection](assets/branding/quantix/screenshots/05-modified-record-rejection.png)
- [Verified invalid calculation](assets/branding/quantix/screenshots/06-verified-invalid-calculation.png)

## Verification and compatibility

New desktop unit conversions default to method version
`1.0.1-draft`, with updated NIST conversion provenance.
Historical version `1.0.0-draft` requests and records remain
supported.

The bundled unit conversion example uses the historical
method version and demonstrates continued compatibility.

Successful record verification establishes reproducibility
under the supported calculation implementation. It does not
establish factual input accuracy, author identity, source
authenticity or authorization to execute operational decisions.

## Run from a Windows ZIP

If you received a Windows ZIP, choose **Extract All** and keep the files
together. Open the extracted folder and launch **CalcBench.Desktop.exe**.
Follow `Start here.txt` for setup. The app uses Python 3.11 or later.
ZIPs that omit the .NET runtime require the .NET 10 Desktop Runtime.

## Build from source

Use the .NET 10 SDK to build. The folder produced by these commands uses
the .NET 10 Desktop Runtime and Python 3.11 or later.

Run these commands from the repository root.

```powershell
dotnet publish desktop/CalcBench.Desktop.csproj -c Release --self-contained false
.\desktop\bin\Release\net10.0-windows\publish\CalcBench.Desktop.exe
```

Keep the files in the published folder together.

## Help and examples

Press **F1** to open Help. **Load example** opens the bundled sample.
Use **Check setup** to check Python or **Choose Python…** to select an
installed interpreter. Press **F6** to focus the latest status message.

[Setup and troubleshooting](https://github.com/jeremylongworth-source/Quantix/wiki/Getting-Started) ·
[Common use cases](https://github.com/jeremylongworth-source/Quantix/wiki/Common-Use-Cases) ·
[Keyboard and accessibility](https://github.com/jeremylongworth-source/Quantix/wiki/Keyboard-and-Accessibility)

## Try the included example

1. In **Help (F1)**, choose **Load example**. You can also browse for [the unit conversion request](examples/unit-conversion.json) using **Import request**.
2. Confirm the result is **2000 g**, with an exact value of **2000/1**.
3. Choose **Save record**, then **Open and verify record** to replay the saved calculation.

Use the method picker for unit conversion, reorder points, material yield, overall equipment effectiveness (OEE), simple return on investment, or constant-savings payback. To continue from Flux, copy the exported request path and choose **Import
copied request** in Quantix.
[Flux source repository](https://github.com/jeremylongworth-source/Flux)

## Run from the command line

```powershell
python -B calcbench.py methods
python -B calcbench.py calculate examples/unit-conversion.json
```

Use `python -B calcbench.py verify RECORD.json` to replay a saved record.

## Run the tests

This runs the local calculation tests and skips the archive-parity test.

```powershell
$env:CALCBENCH_SMOKE_ONLY = "1"
python -B -m unittest discover -s tests -v
```

The commands above use the included source or synthetic data. Archive-backed test fixtures are maintained separately.

## License

[MIT](LICENSE)

## Project and community

PMGate Quantix is part of the [PMGate ecosystem](https://pmgate.ai/).
The documented desktop workflow targets Windows; other platform
support is not claimed here. See the installation and testing
instructions above for prerequisites and verification.

- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Code of conduct](CODE_OF_CONDUCT.md)
- [Changelog](CHANGELOG.md)
- [Report an issue](https://github.com/jeremylongworth-source/Quantix/issues)

## Support development

If PMGate Quantix is useful to you, consider
[sponsoring development on GitHub](https://github.com/sponsors/jeremylongworth-source).
