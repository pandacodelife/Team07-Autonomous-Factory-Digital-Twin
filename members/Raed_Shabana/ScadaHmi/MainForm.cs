using System.Net.Http;

namespace ScadaHmi;

internal sealed class MainForm : Form
{
    private readonly FactoryClient api = new();
    private readonly ComboBox scenarios = new() { DropDownStyle = ComboBoxStyle.DropDownList, Width = 155 };
    private readonly ComboBox history = new() { DropDownStyle = ComboBoxStyle.DropDownList, Width = 290 };
    private readonly NumericUpDown seed = new() { Minimum = -1000000, Maximum = 1000000, Value = 42, Width = 85 };
    private readonly NumericUpDown jitter = new() { Minimum = 0, Maximum = 5, Width = 48 };
    private readonly CheckBox workers = new() { Text = "Operators", Checked = true, AutoSize = true };
    private readonly TrackBar timeline = new() { Minimum = 0, Maximum = 480, TickStyle = TickStyle.None, Dock = DockStyle.Fill };
    private readonly Label connection = new() { AutoSize = true, Text = "Not connected" };
    private readonly Label minute = new() { AutoSize = true, Text = "Minute 0" };
    private readonly Label totals = new() { AutoSize = true, Text = "Run a scenario to see shift totals." };
    private readonly Label flowM1 = FlowTag("M1  /  —"), flowM2 = FlowTag("M2  /  —");
    private readonly Label alarm = new() { AutoSize = true, Text = "No run selected" };
    private readonly Label error = new() { AutoSize = true, MaximumSize = new Size(1000, 0) };
    private readonly DataGridView machineGrid = Grid(), workerGrid = Grid(), eventGrid = Grid();
    private readonly CheckBox faultsOnly = new() { Text = "Fault events only", AutoSize = true };
    private readonly Button runButton = Button("Run scenario"), loadButton = Button("Load run"), connectButton = Button("Refresh API"), playButton = Button("Play"), exportButton = Button("Export CSV");
    private readonly System.Windows.Forms.Timer playback = new() { Interval = 400 };
    private readonly System.Windows.Forms.Timer scrub = new() { Interval = 150 };
    private Run? current;
    private FactoryEvent[] events = [];
    private bool busy, connected, closing;
    private int requestVersion;

    public MainForm()
    {
        Text = "Team 07 | Factory SCADA HMI";
        MinimumSize = new Size(950, 720); Size = new Size(1200, 850);
        StartPosition = FormStartPosition.CenterScreen; AutoScaleMode = AutoScaleMode.Dpi;
        Font = new Font("Segoe UI", 10); BackColor = Color.FromArgb(240, 244, 247);
        var root = new TableLayoutPanel { Dock = DockStyle.Fill, Padding = new Padding(16), ColumnCount = 1, RowCount = 10 };
        root.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
        for (int i = 0; i < 7; i++) root.RowStyles.Add(new RowStyle(SizeType.AutoSize));
        root.RowStyles.Add(new RowStyle(SizeType.Percent, 34));
        root.RowStyles.Add(new RowStyle(SizeType.Percent, 66));
        root.RowStyles.Add(new RowStyle(SizeType.AutoSize));
        Controls.Add(root);
        var heading = new Label { Text = "FACTORY CONTROL ROOM  /  VIRTUAL MONITORING", AutoSize = true, Font = new Font(Font, FontStyle.Bold), ForeColor = Color.FromArgb(23, 54, 77), Padding = new Padding(0, 0, 0, 8) };
        root.Controls.Add(heading, 0, 0);
        root.Controls.Add(Bar(connection, connectButton, new Label { Text = "Simulation only — no equipment connection", AutoSize = true }), 0, 1);
        root.Controls.Add(Bar(LabelFor("Scenario"), scenarios, LabelFor("Seed"), seed, LabelFor("Jitter (min)"), jitter, workers, runButton), 0, 2);
        root.Controls.Add(Bar(LabelFor("Saved runs"), history, loadButton, exportButton, faultsOnly), 0, 3);
        root.Controls.Add(Bar(totals, alarm), 0, 4);
        root.Controls.Add(Bar(FlowTag("ORDERS"), FlowTag("→"), flowM1, FlowTag("→"), flowM2, FlowTag("→"), FlowTag("OUTPUT")), 0, 5);
        var replay = new TableLayoutPanel { Dock = DockStyle.Top, Height = 50, ColumnCount = 3 };
        replay.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize)); replay.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100)); replay.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
        replay.Controls.Add(playButton, 0, 0); replay.Controls.Add(timeline, 1, 0); replay.Controls.Add(minute, 2, 0);
        root.Controls.Add(replay, 0, 6);
        var machines = new TableLayoutPanel { Dock = DockStyle.Fill, ColumnCount = 2, RowCount = 1 };
        machines.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 54)); machines.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 46));
        machines.Controls.Add(Group("Machine tags / queues", machineGrid), 0, 0); machines.Controls.Add(Group("Operator workload (dedicated)", workerGrid), 1, 0);
        root.Controls.Add(machines, 0, 7);
        root.Controls.Add(Group("Historical event log — up to selected minute", eventGrid), 0, 8);
        error.ForeColor = Color.DarkRed; root.Controls.Add(error, 0, 9);
        connectButton.Click += async (_, _) => await Execute(Connect);
        runButton.Click += async (_, _) => await Execute(StartRun);
        loadButton.Click += async (_, _) => await Execute(LoadRun);
        exportButton.Click += async (_, _) => await Execute(Export);
        scenarios.SelectedIndexChanged += (_, _) => { if (scenarios.SelectedItem is Scenario s) jitter.Maximum = Math.Max(0, s.ArrivalIntervalMin - 1); };
        faultsOnly.CheckedChanged += (_, _) => RenderEvents();
        timeline.ValueChanged += (_, _) => { requestVersion++; minute.Text = $"Minute {timeline.Value}"; scrub.Stop(); scrub.Start(); };
        scrub.Tick += async (_, _) => { scrub.Stop(); await RefreshSnapshot(); };
        playButton.Click += (_, _) => { if (playback.Enabled) StopPlayback(); else { if (timeline.Value == timeline.Maximum) timeline.Value = 0; playback.Start(); playButton.Text = "Pause"; } };
        playback.Tick += (_, _) => { if (busy) return; if (timeline.Value >= timeline.Maximum) StopPlayback(); else timeline.Value = Math.Min(timeline.Maximum, timeline.Value + 5); };
        Shown += async (_, _) => await Execute(Connect);
        FormClosing += (_, _) => { closing = true; requestVersion++; playback.Stop(); scrub.Stop(); };
        FormClosed += (_, _) => { playback.Dispose(); scrub.Dispose(); api.Dispose(); };
        ControlsEnabled();
    }
    private static Button Button(string text) => new() { Text = text, AutoSize = true, Padding = new Padding(5, 2, 5, 2) };
    private static Label FlowTag(string text) => new() { Text = text, AutoSize = true, Padding = new Padding(12, 8, 12, 8), BackColor = Color.FromArgb(225, 233, 239), ForeColor = Color.FromArgb(23, 54, 77) };
    private static Label LabelFor(string text) => new() { Text = text, AutoSize = true, Padding = new Padding(0, 7, 0, 0) };
    private static FlowLayoutPanel Bar(params Control[] controls)
    {
        var panel = new FlowLayoutPanel { Dock = DockStyle.Top, AutoSize = true, WrapContents = true, Padding = new Padding(0, 2, 0, 2) };
        panel.Controls.AddRange(controls); return panel;
    }
    private static GroupBox Group(string title, Control content)
    { var box = new GroupBox { Text = title, Dock = DockStyle.Fill, Padding = new Padding(8) }; box.Controls.Add(content); return box; }
    private static DataGridView Grid() => new()
    {
        Dock = DockStyle.Fill, ReadOnly = true, AllowUserToAddRows = false, AllowUserToDeleteRows = false,
        AutoSizeColumnsMode = DataGridViewAutoSizeColumnsMode.Fill, RowHeadersVisible = false,
        BackgroundColor = Color.White, BorderStyle = BorderStyle.None, SelectionMode = DataGridViewSelectionMode.FullRowSelect,
        MultiSelect = false, AutoGenerateColumns = true
    };
    private void ControlsEnabled()
    {
        connectButton.Enabled = !busy; runButton.Enabled = !busy && connected && scenarios.SelectedItem != null;
        loadButton.Enabled = !busy && connected && history.Items.Count > 0;
        exportButton.Enabled = !busy && connected && current != null;
        timeline.Enabled = playButton.Enabled = !busy && connected && current != null;
    }
    private void StopPlayback() { playback.Stop(); playButton.Text = "Play"; }
    private async Task Execute(Func<Task> action)
    {
        if (busy || closing) return;
        StopPlayback(); scrub.Stop(); requestVersion++; busy = true; error.Text = ""; ControlsEnabled();
        try { await action(); }
        catch (Exception ex) { if (!closing) { error.Text = ex.Message; if (ex is HttpRequestException or TaskCanceledException) { connected = false; connection.Text = "API unavailable — refresh to reconnect"; } } }
        finally { busy = false; if (!closing) ControlsEnabled(); }
    }
    private async Task Connect()
    {
        var available = await api.Scenarios(); var saved = await api.History(); if (closing) return;
        scenarios.DataSource = available; history.DataSource = saved; connected = true; connection.Text = "API connected — local";
        if (current != null) { await ShowSnapshot(current.RunId, timeline.Value, requestVersion); }
    }
    private async Task StartRun()
    {
        if (scenarios.SelectedItem is not Scenario s) return;
        var result = await api.Start(s.ScenarioId, (int)seed.Value, (int)jitter.Value, workers.Checked);
        await SelectRun(result); var saved = await api.History(); if (!closing) history.DataSource = saved;
    }
    private async Task LoadRun()
    { if (history.SelectedItem is Run r) await SelectRun(await api.Details(r.RunId)); }
    private async Task SelectRun(Run r)
    {
        var list = await api.Events(r.RunId);
        if (closing) return;
        current = r; events = list; timeline.Maximum = r.Scenario.HorizonMin; timeline.Value = timeline.Maximum; scrub.Stop();
        minute.Text = $"Minute {timeline.Value}";
        var s = r.Summary;
        totals.Text = $"Shift totals | Orders {s.Orders} | Completed {s.Completed} | Open {s.Unfinished} | {s.ThroughputPerHour:F2} jobs/h | Wait {s.MeanWaitMin?.ToString("F2") ?? "—"} min | WIP {s.MeanWip:F2}";
        await ShowSnapshot(r.RunId, timeline.Value, requestVersion);
    }
    private async Task RefreshSnapshot()
    {
        if (closing || busy || !connected || current == null) return;
        var version = requestVersion; var id = current.RunId; var t = timeline.Value;
        try { await ShowSnapshot(id, t, version); }
        catch (Exception ex) { if (!closing && version == requestVersion) { StopPlayback(); error.Text = ex.Message; if (ex is HttpRequestException or TaskCanceledException) { connected = false; connection.Text = "API unavailable — refresh to reconnect"; } ControlsEnabled(); } }
    }
    private async Task ShowSnapshot(string id, int t, int version)
    {
        var s = await api.State(id, t);
        if (closing || version != requestVersion || current?.RunId != id) return;
        machineGrid.DataSource = s.Machines.Select(m => new { Machine = m.MachineId, State = m.Status.ToUpperInvariant(), Job = m.JobId ?? "—", Queue = m.QueueSize, BusyMin = m.BusyMin, DownMin = m.DowntimeMin }).ToArray();
        workerGrid.DataSource = s.Workers.Select(w => new { Worker = w.WorkerId, Machine = w.MachineId, BusyMin = w.BusyMin, AvailableMin = w.AvailableMin, UsePercent = Math.Round(w.UtilizationPercent, 1), Review = w.ReviewRequired ? "REVIEW" : "Normal" }).ToArray();
        foreach (DataGridViewRow row in machineGrid.Rows)
        {
            var status = Convert.ToString(row.Cells["State"].Value);
            row.Cells["State"].Style.ForeColor = status == "FAULT" ? Color.DarkRed : status == "BUSY" ? Color.DarkGreen : Color.Black;
        }
        foreach (var m in s.Machines)
        {
            var tag = m.MachineId == "M1" ? flowM1 : flowM2;
            tag.Text = $"{m.MachineId} / {m.Status.ToUpperInvariant()} / Queue {m.QueueSize}";
            tag.BackColor = m.Status == "fault" ? Color.MistyRose : m.Status == "busy" ? Color.Honeydew : Color.FromArgb(225, 233, 239);
        }
        var faults = s.Machines.Where(m => m.Status == "fault").Select(m => m.MachineId).ToArray();
        alarm.Text = $"Replay {s.TimeMin} min | WIP {s.Wip} | Completed {s.Completed} | " + (faults.Length == 0 ? "No active faults" : "FAULT: " + string.Join(", ", faults));
        alarm.ForeColor = faults.Length == 0 ? Color.DarkGreen : Color.DarkRed;
        RenderEvents();
    }
    private void RenderEvents()
    {
        eventGrid.DataSource = events.Where(e => e.TimeMin <= timeline.Value && (!faultsOnly.Checked || e.EventType.StartsWith("fault_", StringComparison.Ordinal) || e.EventType is "operation_paused" or "operation_resumed"))
            .OrderByDescending(e => e.Sequence).Select(e => new { Minute = e.TimeMin, Event = e.EventType, Machine = e.ResourceId ?? "—", Job = e.JobId ?? "—", e.Sequence }).ToArray();
    }
    private async Task Export()
    {
        if (current == null) return;
        using var dialog = new SaveFileDialog { Filter = "Event history CSV|*.csv|Shift summary CSV|*.csv|Full run JSON|*.json", FileName = $"factory-{current.RunId}", AddExtension = true };
        if (dialog.ShowDialog(this) != DialogResult.OK) return;
        var format = dialog.FilterIndex == 2 ? "summary_csv" : dialog.FilterIndex == 3 ? "json" : "csv";
        var bytes = await api.Export(current.RunId, format); await File.WriteAllBytesAsync(dialog.FileName, bytes);
    }
}
