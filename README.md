# PMGate Quantix

Run deterministic unit conversions, inventory reorder-point calculations, manufacturing yield and OEE, and simple finance calculations. Quantix saves replayable records with exact fractions, display values, and provenance.

## Windows desktop

Build from the repository root with the .NET 10 SDK:

```powershell
dotnet publish desktop/CalcBench.Desktop.csproj -c Release --self-contained false
.\desktop\bin\Release\net10.0-windows\publish\CalcBench.Desktop.exe
```

Keep the published folder together. The target machine needs the .NET 10
Desktop Runtime and Python 3.11 or later. Set `CALCBENCH_PYTHON` if you need
to select a specific Python executable.

Choose **Import request** and open `examples/unit-conversion.json`. The result is 2000 g, exactly 2000/1. Choose **Save record**, then **Open and verify record** to replay it. For other calculations, choose a method and fill out the form.

## Command line

```powershell
python -B calcbench.py methods
python -B calcbench.py calculate examples/unit-conversion.json
```

Use `python -B calcbench.py verify RECORD.json` to replay a saved record.

## Tests

Run the tests that use synthetic inputs from a fresh checkout:

```powershell
$env:CALCBENCH_SMOKE_ONLY = "1"
python -B -m unittest discover -s tests -v
```

The public repository includes synthetic examples. The optional archive
parity checks require separately supplied research fixtures.

## License

[MIT](LICENSE)
