using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using Azure.Messaging.EventHubs;
using Microsoft.Azure.Functions.Worker;
using Microsoft.Data.SqlClient;
using Microsoft.Extensions.Logging;

namespace CCFAI.Bewaking.Function;

public class Detectie
{
    [JsonPropertyName("id")] public int Id { get; set; }
    [JsonPropertyName("device_id")] public string DeviceId { get; set; } = "";
    [JsonPropertyName("timestamp")] public DateTimeOffset Timestamp { get; set; }
    [JsonPropertyName("person_count")] public int PersonCount { get; set; }
    [JsonPropertyName("confidence")] public double Confidence { get; set; }
    [JsonPropertyName("image_file")] public string ImageFile { get; set; } = "";
    [JsonPropertyName("image")] public string? Image { get; set; }
    [JsonPropertyName("face_status")] public string? FaceStatus { get; set; }
    [JsonPropertyName("face_score")] public double? FaceScore { get; set; }
}

public class VerwerkDetectie
{
    private static readonly HttpClient Http = new() { Timeout = TimeSpan.FromSeconds(30) };
    private readonly ILogger<VerwerkDetectie> _logger;

    public VerwerkDetectie(ILogger<VerwerkDetectie> logger)
    {
        _logger = logger;
    }

    [Function(nameof(VerwerkDetectie))]
    public async Task Run(
        [EventHubTrigger("%EventHubName%", Connection = "IoTHubConnectionString")] EventData[] events)
    {
        string? connectionString = Environment.GetEnvironmentVariable("SqlConnectionString");

        foreach (EventData e in events)
        {
            string body = Encoding.UTF8.GetString(e.Body.ToArray());
            Detectie? detectie = JsonSerializer.Deserialize<Detectie>(body);
            if (detectie is null)
            {
                _logger.LogWarning("Bericht kon niet gelezen worden.");
                continue;
            }

            // Foto laten analyseren door Azure AI Vision (mislukt het, dan bewaren we de detectie toch)
            int? visionPersonen = null;
            string? visionTags = null;
            if (!string.IsNullOrEmpty(detectie.Image))
            {
                try
                {
                    (visionPersonen, visionTags) = await AnalyseerAsync(detectie.Image);
                }
                catch (Exception ex)
                {
                    _logger.LogWarning("Vision-analyse mislukt: {fout}", ex.Message);
                }
            }

            const string sql = @"
                IF NOT EXISTS (SELECT 1 FROM dbo.Detecties WHERE DeviceId = @device AND PiDetectieId = @piId)
                INSERT INTO dbo.Detecties
                    (DeviceId, PiDetectieId, Tijdstip, PersonCount, Confidence, ImageFile, VisionPersonen, VisionTags, Status, Score)
                VALUES (@device, @piId, @tijd, @count, @conf, @image, @vPersonen, @vTags, @status, @score);";

            await using var connection = new SqlConnection(connectionString);
            await connection.OpenAsync();
            await using var command = new SqlCommand(sql, connection);
            command.Parameters.AddWithValue("@device", detectie.DeviceId);
            command.Parameters.AddWithValue("@piId", detectie.Id);
            command.Parameters.AddWithValue("@tijd", detectie.Timestamp);
            command.Parameters.AddWithValue("@count", detectie.PersonCount);
            command.Parameters.AddWithValue("@conf", detectie.Confidence);
            command.Parameters.AddWithValue("@image", detectie.ImageFile);
            command.Parameters.AddWithValue("@vPersonen", (object?)visionPersonen ?? DBNull.Value);
            command.Parameters.AddWithValue("@vTags", (object?)visionTags ?? DBNull.Value);
            command.Parameters.AddWithValue("@status", detectie.FaceStatus ?? "nieuw");
            command.Parameters.AddWithValue("@score", (object?)detectie.FaceScore ?? DBNull.Value);
            await command.ExecuteNonQueryAsync();

            _logger.LogInformation(
                "Detectie #{id}: gezicht {status} (score {score}), Vision: {personen} personen",
                detectie.Id, detectie.FaceStatus, detectie.FaceScore, visionPersonen);
        }
    }

    private static async Task<(int personen, string tags)> AnalyseerAsync(string imageBase64)
    {
        string endpoint = Environment.GetEnvironmentVariable("VisionEndpoint")!.TrimEnd('/');
        string key = Environment.GetEnvironmentVariable("VisionKey")!;
        byte[] bytes = Convert.FromBase64String(imageBase64);

        string url = $"{endpoint}/computervision/imageanalysis:analyze?api-version=2023-10-01&features=tags,people";
        using var request = new HttpRequestMessage(HttpMethod.Post, url);
        request.Headers.Add("Ocp-Apim-Subscription-Key", key);
        request.Content = new ByteArrayContent(bytes);
        request.Content.Headers.ContentType = new MediaTypeHeaderValue("application/octet-stream");

        using HttpResponseMessage response = await Http.SendAsync(request);
        string json = await response.Content.ReadAsStringAsync();
        if (!response.IsSuccessStatusCode)
        {
            throw new Exception($"Vision {(int)response.StatusCode}: {json}");
        }

        using JsonDocument doc = JsonDocument.Parse(json);
        JsonElement root = doc.RootElement;

        int personen = 0;
        if (root.TryGetProperty("peopleResult", out JsonElement people))
        {
            foreach (JsonElement p in people.GetProperty("values").EnumerateArray())
            {
                if (p.GetProperty("confidence").GetDouble() >= 0.5)
                {
                    personen++;
                }
            }
        }

        var tags = new List<string>();
        bool persoonInTags = false;
        if (root.TryGetProperty("tagsResult", out JsonElement tagsResult))
        {
            foreach (JsonElement t in tagsResult.GetProperty("values").EnumerateArray())
            {
                string naam = t.GetProperty("name").GetString() ?? "";
                double zekerheid = t.GetProperty("confidence").GetDouble();

                if (naam == "person" && zekerheid >= 0.8)
                {
                    persoonInTags = true;
                }
                if (tags.Count < 5)
                {
                    tags.Add(naam);
                }
            }
        }

        // Vond Vision geen volledige persoon, maar wel de tag "person" met hoge zekerheid, tel dan 1
        if (personen == 0 && persoonInTags)
        {
            personen = 1;
        }

        return (personen, string.Join(", ", tags));
    }
}