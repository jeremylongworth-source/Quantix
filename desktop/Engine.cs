using System.Diagnostics;
using System.IO;
using System.Text;
using System.Text.Json;

namespace CalcBench.Desktop;

internal static class Engine
{
    public static async Task<JsonElement> Run(string verb, string? input = null)
    {
        var script = Path.Combine(AppContext.BaseDirectory, "calcbench.py");
        if (!File.Exists(script))
            throw new InvalidOperationException("Quantix cannot find calcbench.py. Restore or re-extract the full published folder, then reopen Quantix.");

        var start = new ProcessStartInfo
        {
            FileName = Environment.GetEnvironmentVariable("CALCBENCH_PYTHON") ?? "python",
            UseShellExecute = false, CreateNoWindow = true,
            RedirectStandardOutput = true, RedirectStandardError = true,
            StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8
        };
        start.Environment["PYTHONIOENCODING"] = "utf-8";
        start.ArgumentList.Add("-B");
        start.ArgumentList.Add(script);
        start.ArgumentList.Add(verb);
        var temp = input is null ? null : Path.GetTempFileName();
        try
        {
            if (temp is not null)
            {
                await File.WriteAllTextAsync(temp, input!);
                start.ArgumentList.Add(temp);
            }
            Process process;
            try { process = Process.Start(start) ?? throw new InvalidOperationException("Could not start Python."); }
            catch (System.ComponentModel.Win32Exception error)
            {
                throw new InvalidOperationException("Install Python or set CALCBENCH_PYTHON to its executable.", error);
            }
            using (process)
            {
                var output = process.StandardOutput.ReadToEndAsync();
                var errors = process.StandardError.ReadToEndAsync();
                using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(20));
                try { await process.WaitForExitAsync(timeout.Token); }
                catch (OperationCanceledException)
                {
                    try { process.Kill(entireProcessTree: true); }
                    catch (InvalidOperationException) { }
                    await process.WaitForExitAsync();
                    throw new InvalidOperationException("Calculation timed out.");
                }
                var raw = await output;
                var diagnostics = (await errors).Trim();
                if (string.IsNullOrWhiteSpace(raw))
                    throw new InvalidOperationException($"CalcBench returned no JSON. {diagnostics}");
                using var document = JsonDocument.Parse(raw);
                var result = document.RootElement;
                if (result.TryGetProperty("error", out var reason))
                    throw new InvalidOperationException($"CalcBench reported {reason.GetString()}.");
                if (process.ExitCode != 0 && !(verb == "calculate" && process.ExitCode == 2 &&
                        result.TryGetProperty("calculation", out _)))
                    throw new InvalidOperationException($"CalcBench exited with code {process.ExitCode}. {diagnostics}");
                return result.Clone();
            }
        }
        finally
        {
            if (temp is not null) File.Delete(temp);
        }
    }
}
