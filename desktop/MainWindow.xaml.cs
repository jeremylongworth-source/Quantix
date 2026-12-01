using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Automation.Peers;
using System.Windows.Controls;
using System.Windows.Input;
using Microsoft.Win32;

namespace CalcBench.Desktop;

public partial class MainWindow : Window
{
    private async void ShowHelp(object sender, ExecutedRoutedEventArgs e)
    {
        var help = new HelpWindow(canChangePython: !operationRunning) { Owner = this };
        var loadExample = help.ShowDialog() == true;
        if (operationRunning)
        {
            if (loadExample)
            {
                Announce("Wait for the current operation to finish before loading the example.");
                Status.Focus();
            }
            return;
        }

        if (MethodPicker.ItemsSource is null && (help.PythonChanged || loadExample))
            await LoadMethods();
        if (loadExample && MethodPicker.ItemsSource is not null)
            await LoadJson(HelpWindow.ExamplePath, verify: false);
    }

    private void FocusStatusOnF6(object sender, KeyEventArgs e)
    {
        if (e.Key == Key.F6 && Keyboard.Modifiers == ModifierKeys.None)
            e.Handled = Status.Focus();
    }

    private readonly Dictionary<string, Control> editors = new();
    private readonly Dictionary<string, Dictionary<string, string>> methodInputs = new();
    private string schema = "";
    private string? savedRecord;
    private string? recordFolder;
    private JsonElement? recordedRequest;

    private bool operationRunning;

    public MainWindow()
    {
        InitializeComponent();
        Closing += (_, args) =>
        {
            if (!operationRunning) return;
            args.Cancel = true;
            Announce("Quantix is still working. Wait for the operation to finish before closing.");
        };
        Fields.AddHandler(TextBox.TextChangedEvent, new TextChangedEventHandler((_, _) => QueueResultStateUpdate()));
        Fields.AddHandler(ComboBox.SelectionChangedEvent,
            new SelectionChangedEventHandler((_, _) => QueueResultStateUpdate()));
        Loaded += async (_, _) =>
        {
            await LoadMethods();
            MethodPicker.Focus();
        };
    }

    private Task LoadMethods() => Execute(async () =>
    {
        var catalog = await Engine.Run("methods");
        schema = catalog.GetProperty("schema_version").GetString()!;
        var methods = catalog.GetProperty("methods").EnumerateArray()
            .Select(entry => new Method(entry.GetProperty("method").GetString()!, entry)).ToArray();
        MethodPicker.ItemsSource = methods;
        MethodPicker.SelectedItem = methods.FirstOrDefault(method => method.Id == "units.convert")
            ?? methods.FirstOrDefault();
        Announce("Select a calculation method and enter its inputs.");
    });

    private void ChangeMethod(object sender, SelectionChangedEventArgs e)
    {
        if (e.RemovedItems.Count == 1 && e.RemovedItems[0] is Method previous)
            methodInputs[previous.Id] = editors.ToDictionary(field => field.Key, field => InputValue(field.Value));

        if (MethodPicker.SelectedItem is not Method method) return;
        methodInputs.TryGetValue(method.Id, out var previousInputs);
        Fields.Children.Clear();
        editors.Clear();
        foreach (var field in method.Descriptor.GetProperty("fields").EnumerateObject())
        {
            var label = LabelFor(field.Name);
            Control input;
            if (field.Value.TryGetProperty("enum", out var choices))
                input = new ComboBox { ItemsSource = choices.EnumerateArray().Select(value => value.GetString()).ToArray() };
            else if (method.Id == "units.convert" && field.Name is "from" or "to")
                input = new ComboBox { IsEditable = true, ItemsSource = new[] {
                    "kg", "g", "m", "cm", "min", "h", "day", "week", "kWh", "MWh", "K", "degC", "degF", "deltaC", "deltaF"
                }};
            else
                input = new TextBox { MaxLength = 80 };
            input.MinHeight = 26;
            if (previousInputs?.TryGetValue(field.Name, out var value) == true)
                SetInputValue(input, value);
            AutomationProperties.SetName(input, label);
            Fields.Children.Add(new Label { Content = label, Target = input });
            Fields.Children.Add(input);
            editors.Add(field.Name, input);
        }
        UpdateResultState();
    }

    private string? BuildRequest()
    {
        if (MethodPicker.SelectedItem is not Method method)
        {
            Announce("Select a calculation method first.");
            MethodPicker.Focus();
            return null;
        }
        var inputs = new Dictionary<string, string>();
        foreach (var field in method.Descriptor.GetProperty("fields").EnumerateObject())
        {
            var editor = editors[field.Name];
            var value = InputValue(editor);
            if (string.IsNullOrWhiteSpace(value) ||
                (field.Value.TryGetProperty("pattern", out var pattern) && !Regex.IsMatch(value, pattern.GetString()!)))
            {
                Announce($"Enter a valid value for {LabelFor(field.Name)}.");
                editor.BringIntoView();
                editor.Focus();
                return null;
            }
            inputs.Add(field.Name, value);
        }
        return JsonSerializer.Serialize(new { schema_version = schema, method = method.Id,
            method_version = method.Descriptor.GetProperty("version").GetString(), inputs });
    }

    private async void Calculate(object sender, RoutedEventArgs e)
    {
        if (BuildRequest() is { } request)
            await Execute(async () =>
            {
                Announce("Calculating…");
                ShowRecord(await Engine.Run("calculate", request));
            });
    }

    private async void ExportRequest(object sender, RoutedEventArgs e)
    {
        if (BuildRequest() is not { } request) return;
        await Execute(async () =>
        {
            var picker = new SaveFileDialog { Filter = "JSON files (*.json)|*.json", DefaultExt = ".json",
                AddExtension = true, FileName = "request.json", OverwritePrompt = false };
            if (picker.ShowDialog(this) != true) return;
            await using (var stream = new FileStream(picker.FileName, FileMode.CreateNew, FileAccess.Write))
            await using (var writer = new StreamWriter(stream, new UTF8Encoding(false)))
                await writer.WriteLineAsync(request);
            Announce($"Calculation request exported to {picker.FileName}.");
        });
    }

    private async void ImportRequest(object sender, RoutedEventArgs e) => await OpenJson(false);
    private async void OpenRecord(object sender, RoutedEventArgs e) => await OpenJson(true);

    private async void ImportCopiedRequest(object sender, RoutedEventArgs e)
    {
        try
        {
            await ImportRequestPath(Clipboard.GetText());
        }
        catch (ExternalException)
        {
            Announce("Could not read the clipboard. Try again or choose Import request to browse for the file.");
        }
    }

    private async Task ImportRequestPath(string copiedPath)
    {
        var path = copiedPath.Trim();
        if (path.Length >= 2 && path[0] == '"' && path[^1] == '"')
            path = path[1..^1];

        if (path.Length > 32767 || path.IndexOfAny(['\r', '\n', '\0', '"']) >= 0 ||
            !Path.IsPathFullyQualified(path) || !string.Equals(Path.GetExtension(path), ".json", StringComparison.OrdinalIgnoreCase))
        {
            Announce("Copy the full path to a JSON request. In Flux, choose Copy exported request path.");
            return;
        }

        if (!File.Exists(path))
        {
            Announce("The copied request file is unavailable. Copy its current path or choose Import request.");
            return;
        }

        await LoadJson(path, verify: false);
    }

    private async Task OpenJson(bool verify)
    {
        var picker = new OpenFileDialog { Filter = "JSON files (*.json)|*.json",
            Title = verify ? "Open and verify a calculation record" : "Import a calculation request" };
        if (picker.ShowDialog(this) == true) await LoadJson(picker.FileName, verify);
    }

    private void ClearRecord(string message)
    {
        savedRecord = null;
        recordedRequest = null;
        recordFolder = null;
        SaveButton.IsEnabled = false;
        ResultState.Text = "";
        Result.Text = message;
    }

    private Task LoadJson(string path, bool verify) => Execute(async () =>
    {
        if (verify)
            ClearRecord("Verifying calculation record...");

        Announce(verify ? "Verifying calculation record..." : "Calculating imported request...");

        try
        {
            using var file = File.OpenRead(path);
            var limit = verify ? 1048576 : 65536;
            if (file.Length > limit) throw new InvalidOperationException($"Choose a JSON file no larger than {limit} bytes.");
            using var reader = new StreamReader(file, new UTF8Encoding(false, true), false);
            var content = await reader.ReadToEndAsync();
            if (!verify)
            {
                ShowRecord(await Engine.Run("calculate", content), populate: true,
                    sourcePath: path == HelpWindow.ExamplePath ? null : path);
                return;
            }
            await Engine.Run("verify", content);
            using var document = JsonDocument.Parse(content);
            ShowRecord(document.RootElement, populate: true, verified: true, sourcePath: path);
        }
        catch (Exception error) when (verify)
        {
            ClearRecord($"Record verification failed.\nNo record loaded.\n\n{error.Message}");
            Announce($"Record verification failed. {error.Message}");
        }
    });

    private void SaveRecord(object sender, RoutedEventArgs e)
    {
        if (savedRecord is null) return;
        if (!InputsMatchRecordedRequest() &&
            MessageBox.Show(this, "The inputs have changed. Save the displayed record with its original inputs?", Title,
                MessageBoxButton.YesNo, MessageBoxImage.Question, MessageBoxResult.No) != MessageBoxResult.Yes)
            return;
        var picker = new SaveFileDialog { Filter = "JSON files (*.json)|*.json", DefaultExt = ".json",
            AddExtension = true, FileName = "calculation.json", OverwritePrompt = false,
            InitialDirectory = Directory.Exists(recordFolder) ? recordFolder : null };
        if (picker.ShowDialog(this) != true) return;
        try
        {
            using var stream = new FileStream(picker.FileName, FileMode.CreateNew, FileAccess.Write);
            using (var writer = new StreamWriter(stream, new UTF8Encoding(false))) writer.WriteLine(savedRecord);
            Announce($"Calculation record saved to {picker.FileName}.");
        }
        catch (IOException error) { Announce($"Choose a new filename. {error.Message}"); }
        catch (UnauthorizedAccessException error) { Announce($"Could not save. {error.Message}"); }
    }

    private void ShowRecord(JsonElement record, bool populate = false, bool verified = false, string? sourcePath = null)
    {
        var request = record.GetProperty("request");
        if (populate)
        {
            MethodPicker.SelectedItem = ((Method[])MethodPicker.ItemsSource)
                .Single(method => method.Id == request.GetProperty("method").GetString());
            foreach (var field in request.GetProperty("inputs").EnumerateObject())
            {
                SetInputValue(editors[field.Name], field.Value.GetString()!);
            }
        }
        var calculation = record.GetProperty("calculation");
        var status = calculation.GetProperty("status").GetString();
        var details = new StringBuilder();
        details.AppendLine($"{calculation.GetProperty("method").GetString()} · {calculation.GetProperty("method_version").GetString()}");
        details.AppendLine($"Status {status}");
        foreach (var result in calculation.GetProperty("results").EnumerateObject())
        {
            var value = result.Value;
            var exact = value.GetProperty("exact");
            details.AppendLine($"{LabelFor(result.Name)}: {value.GetProperty("display_decimal").GetString()} {value.GetProperty("unit").GetString()}");
            details.AppendLine($"Exact: {exact.GetProperty("n").GetString()}/{exact.GetProperty("d").GetString()}");
        }
        foreach (var diagnostic in calculation.GetProperty("diagnostics").EnumerateArray())
            details.AppendLine($"Diagnostic: {diagnostic.GetString()}");
        details.AppendLine();
        details.AppendLine("Inputs used for this result");
        foreach (var input in request.GetProperty("inputs").EnumerateObject())
            details.AppendLine($"{LabelFor(input.Name)}: {input.Value.GetString()}");
        details.AppendLine();
        foreach (var source in calculation.GetProperty("source_refs").EnumerateArray())
            details.AppendLine($"Source: {source.GetString()}");
        details.AppendLine($"Record SHA-256: {record.GetProperty("record_sha256").GetString()}");
        Result.Text = details.ToString();
        savedRecord = JsonSerializer.Serialize(record);
        recordFolder = sourcePath is null ? null : Path.GetDirectoryName(sourcePath);
        recordedRequest = request.Clone();
        UpdateResultState();
        SaveButton.IsEnabled = true;
        Announce(verified ? $"Record verified. Calculation status {status}." : $"Calculation status {status}.");
    }

    private static string InputValue(Control editor) => editor is TextBox text
        ? text.Text : ((ComboBox)editor).Text;

    private static void SetInputValue(Control editor, string value)
    {
        if (editor is TextBox text) text.Text = value;
        else if (editor is ComboBox selector)
        {
            if (selector.IsEditable) selector.Text = value;
            else selector.SelectedItem = value;
        }
    }

    private void QueueResultStateUpdate()
    {
        // Editable combo boxes synchronize their text after the input event.
        _ = Dispatcher.InvokeAsync(UpdateResultState);
    }

    private void UpdateResultState()
    {
        if (recordedRequest is null) return;
        var message = InputsMatchRecordedRequest() ? "" : "Inputs changed. Calculate again to update this result.";
        if (ResultState.Text == message) return;
        ResultState.Text = message;
        UIElementAutomationPeer.CreatePeerForElement(ResultState)?.RaiseAutomationEvent(AutomationEvents.LiveRegionChanged);
    }

    private bool InputsMatchRecordedRequest() =>
        recordedRequest is { } request && MethodPicker.SelectedItem is Method method &&
        method.Id == request.GetProperty("method").GetString() &&
        request.GetProperty("inputs").EnumerateObject().All(field =>
            editors.TryGetValue(field.Name, out var editor) && InputValue(editor) == field.Value.GetString());

    private async Task Execute(Func<Task> operation)
    {
        operationRunning = true;
        var focused = Keyboard.FocusedElement as UIElement;
        Workspace.IsEnabled = Actions.IsEnabled = false;
        try { await operation(); }
        catch (Exception error) { Announce(error.Message); }
        finally
        {
            operationRunning = false;
            Workspace.IsEnabled = Actions.IsEnabled = MethodPicker.ItemsSource is not null;
            if (IsActive && Workspace.IsEnabled)
            {
                if (focused is { IsEnabled: true, IsVisible: true } && focused.Focusable)
                    focused.Focus();
                else
                    MethodPicker.Focus();
            }
        }
    }

    private void Announce(string text)
    {
        Status.Text = text;
        UIElementAutomationPeer.CreatePeerForElement(Status)?.RaiseAutomationEvent(AutomationEvents.LiveRegionChanged);
    }

    private static string LabelFor(string name) => char.ToUpperInvariant(name[0]) + name[1..].Replace('_', ' ');

    private sealed record Method(string Id, JsonElement Descriptor)
    {
        public override string ToString() => Id switch
        {
            "units.convert" => "Unit conversion",
            "inventory.reorder-point.simple" => "Inventory reorder point",
            "manufacturing.material-yield.simple" => "Material yield",
            "manufacturing.oee.standard-components" => "Overall equipment effectiveness",
            "finance.roi.simple" => "Simple return on investment",
            "finance.payback.constant-savings" => "Constant-savings payback",
            _ => Id
        };
    }
}
