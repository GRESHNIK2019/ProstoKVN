using System.IO;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace ProstoKVN;

public static class RouteShare
{
    private const string Format = "prostokvn-routes";
    private const int MaxBytes = 2 * 1024 * 1024;
    private const int MaxRules = 5000;
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        WriteIndented = true,
        MaxDepth = 8,
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow
    };

    private sealed record Item(string Target, string Route, string Label, bool Enabled, bool BypassTun);
    private sealed record Document(string Format, int Version, Item?[] Rules);

    public static (byte[] Data, int Count, int Skipped) Export(IEnumerable<RouteRule> rules)
    {
        var items = new List<Item>();
        int skipped = 0;
        var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (var rule in rules.Where(r => r.Manual || r.MyRuleEnabled == true)
                     .OrderBy(r => string.IsNullOrEmpty(r.Preset) ? 0 : 1)
                     .ThenByDescending(r => r.UpdatedUtc))
        {
            if (!RoutingPolicy.IsCurrent(rule) || !RouteTarget.TryParse(rule.Domain, out var target)
                || target.Kind == RouteTargetKind.ProcessPath || rule.Route is not ("VEGA" or "DIRECT" or "REJECT")
                || !seen.Add(target.Value))
            {
                skipped++;
                continue;
            }
            items.Add(new(target.Value, rule.Route, rule.Label ?? "", rule.IncludedInMine, RoutingPolicy.IsTunBypass(rule)));
            if (items.Count > MaxRules) throw new InvalidDataException("Слишком много правил для одного файла.");
        }
        var data = JsonSerializer.SerializeToUtf8Bytes(new Document(Format, 1, items.ToArray()), Json);
        if (data.Length > MaxBytes) throw new InvalidDataException("Файл маршрутов превышает 2 МБ.");
        return (data, items.Count, skipped);
    }

    public static List<RouteRule> Read(Stream source)
    {
        // Bound the read before parsing; a file may grow while it is being read.
        var buffer = new byte[MaxBytes + 1];
        int length = source.ReadAtLeast(buffer, buffer.Length, false);
        if (length > MaxBytes) throw new InvalidDataException("Файл маршрутов превышает 2 МБ.");
        ReadOnlySpan<byte> data = buffer.AsSpan(0, length);
        if (data.StartsWith(new byte[] { 0xEF, 0xBB, 0xBF })) data = data[3..];
        var document = JsonSerializer.Deserialize<Document>(data, Json);
        if (document is not { Format: Format, Version: 1, Rules: not null } || document.Rules.Length > MaxRules)
            throw new InvalidDataException("Неподдерживаемый формат файла маршрутов.");
        var rules = new List<RouteRule>(document.Rules.Length);
        var timestamp = DateTime.UtcNow;
        foreach (var item in document.Rules)
        {
            if (item == null || !RouteTarget.TryParse(item.Target, out var target)
                || target.Kind == RouteTargetKind.ProcessPath || item.Route is not ("VEGA" or "DIRECT" or "REJECT")
                || (item.BypassTun && (item.Route != "DIRECT" || !target.IsAddress)))
                throw new InvalidDataException($"Некорректное правило №{rules.Count + 1}.");
            rules.Add(new RouteRule
            {
                Domain = target.Value, Route = item.Route, Label = item.Label ?? "",
                Manual = true, MyRuleEnabled = item.Enabled, BypassTun = item.BypassTun,
                UpdatedUtc = timestamp.AddTicks(-rules.Count)
            });
        }
        return rules;
    }

    public static (List<RouteRule> Added, int Skipped) PlanImport(IEnumerable<RouteRule> existing, IEnumerable<RouteRule> incoming)
    {
        var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (var rule in existing)
            if (RouteTarget.TryParse(rule.Domain, out var target)) seen.Add(target.Value);
        var added = new List<RouteRule>();
        int skipped = 0;
        foreach (var rule in incoming)
        {
            if (seen.Add(rule.Domain)) added.Add(rule);
            else skipped++;
        }
        return (added, skipped);
    }
}
