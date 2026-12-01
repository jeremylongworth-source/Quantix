# PMGate Quantix

Run reproducible calculations and save records that can be replayed. Each record includes exact fractions, display values, and method provenance.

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

PMGate Quantix is part of the [PMGate ecosystem](https://pmgate.ai/). The documented desktop workflow targets Windows; other platform support is not claimed here. See the installation and testing instructions above for prerequisites and verification.

- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Code of conduct](CODE_OF_CONDUCT.md)
- [Changelog](CHANGELOG.md)
- [Report an issue](https://github.com/jeremylongworth-source/Quantix/issues)

## Support development

If PMGate Quantix is useful to you, consider [sponsoring development on GitHub](https://github.com/sponsors/jeremylongworth-source).
