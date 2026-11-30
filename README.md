# PMGate Quantix

Run reproducible calculations and save records that can be replayed. Each record includes exact fractions, display values, and method provenance.

## Build and launch on Windows

Use the .NET 10 SDK to build. To run the desktop app, install the .NET 10
Desktop Runtime and Python 3.11 or later. Set `CALCBENCH_PYTHON` to the full path
of the Python executable if it is outside your PATH.

From the repository root, run:

```powershell
dotnet publish desktop/CalcBench.Desktop.csproj -c Release --self-contained false
.\desktop\bin\Release\net10.0-windows\publish\CalcBench.Desktop.exe
```

Keep the files in the published folder together.

Use **Help (F1)** for an offline quick start. Select **Load example** to open
the bundled files. Use **Check setup** to diagnose Python or **Choose Python…**
to select an installed interpreter. The
[Quantix wiki](https://github.com/jeremylongworth-source/Quantix/wiki) covers
additional workflows and command-line examples.

## Try the included example

1. Choose **Import request** and select [the unit conversion request](examples/unit-conversion.json).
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
