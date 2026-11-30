using System.IO;
using System.Text.Json;

namespace CalcBench.Desktop;

internal static class Engine
{
    public static async Task<JsonElement> Run(string verb, string? input = null)
    {
        var script = PythonRuntime.FindEngine();
        var start = PythonRuntime.CreateStartInfo();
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
            using (var process = PythonRuntime.Start(start))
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
