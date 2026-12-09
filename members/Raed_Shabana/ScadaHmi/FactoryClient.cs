using System.Net.Http.Json;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace ScadaHmi;

internal sealed class FactoryClient : IDisposable
{
    private readonly HttpClient http = new(new HttpClientHandler { AllowAutoRedirect = false, UseProxy = false })
    {
        BaseAddress = new Uri("http://127.0.0.1:8000/"), Timeout = TimeSpan.FromSeconds(15)
    };
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower };

    private async Task<T> Read<T>(HttpResponseMessage response) where T : class
    {
        response.EnsureSuccessStatusCode();
        return await response.Content.ReadFromJsonAsync<T>(Json) ?? throw new InvalidDataException("Empty API response");
    }
    private async Task<T> Get<T>(string path) where T : class
    {
        using var response = await http.GetAsync(path);
        return await Read<T>(response);
    }
    public Task<Scenario[]> Scenarios() => Get<Scenario[]>("scenarios");
    public Task<Run[]> History() => Get<Run[]>("runs?limit=50");
    public async Task<Run> Start(string scenario, int seed, int jitter, bool workers)
    {
        using var response = await http.PostAsJsonAsync("runs", new
        { scenario_id = scenario, seed, arrival_jitter_min = jitter, dedicated_workers = workers });
        return await Read<Run>(response);
    }
    public Task<Run> Details(string id) => Get<Run>($"runs/{Uri.EscapeDataString(id)}");
    public Task<Snapshot> State(string id, int minute) => Get<Snapshot>($"runs/{Uri.EscapeDataString(id)}/state?minute={minute}");
    public Task<FactoryEvent[]> Events(string id) => Get<FactoryEvent[]>($"runs/{Uri.EscapeDataString(id)}/events");
    public Task<byte[]> Export(string id, string format) => http.GetByteArrayAsync($"runs/{Uri.EscapeDataString(id)}/export?format={Uri.EscapeDataString(format)}");
    public void Dispose() => http.Dispose();
}

internal sealed record Scenario(string ScenarioId, int HorizonMin, int ArrivalIntervalMin, int M1Min, int M2Min, int Seed)
{
    public override string ToString() => ScenarioId.Replace('_', ' ');
}
internal sealed record Summary(int Orders, int Completed, int Unfinished, double ThroughputPerHour, double? MeanWaitMin, double MeanWip);
internal sealed record Run(string RunId, Scenario Scenario, Summary Summary)
{
    public override string ToString() => $"{Scenario} | {RunId[..Math.Min(8, RunId.Length)]} | {Summary.Completed} complete";
}
internal sealed record Machine(string MachineId, string Status, string? JobId, int QueueSize, int BusyMin, int DowntimeMin);
internal sealed record Worker(string WorkerId, string MachineId, int BusyMin, int AvailableMin, double UtilizationPercent, bool ReviewRequired);
internal sealed record Snapshot(int TimeMin, int StateVersion, Machine[] Machines, Worker[] Workers, int Arrived, int Completed, int Wip);
internal sealed record FactoryEvent(int TimeMin, int Sequence, string EventType, string? JobId, string? ResourceId);
