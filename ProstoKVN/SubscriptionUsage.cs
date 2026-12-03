using System.Globalization;
using System.Text.Json.Serialization;

namespace ProstoKVN;

public sealed record SubscriptionUsage(long? Upload, long? Download, long? Total, long? Expire)
{
    public static SubscriptionUsage? Parse(IEnumerable<string> headerValues)
    {
        var fields = new Dictionary<string, long>(StringComparer.OrdinalIgnoreCase);
        foreach (string part in headerValues.SelectMany(value => value.Split(';', ',')))
        {
            int separator = part.IndexOf('=');
            if (separator <= 0 || !long.TryParse(part.AsSpan(separator + 1), NumberStyles.Integer,
                CultureInfo.InvariantCulture, out long value) || value < 0) continue;
            fields.TryAdd(part[..separator].Trim(), value);
        }

        long? Read(string key) => fields.TryGetValue(key, out long value) ? value : null;
        long? expire = Read("expire");
        if (expire > DateTimeOffset.MaxValue.ToUnixTimeSeconds()) expire = null;
        var usage = new SubscriptionUsage(Read("upload"), Read("download"), Read("total"), expire);
        return usage == new SubscriptionUsage(null, null, null, null) ? null : usage;
    }

    [JsonIgnore]
    public string TrafficText => $"Лимит: {LimitText}   ·   Потрачено: {UsedText}";

    private string LimitText => Total switch
    {
        null or < 0 => "нет данных",
        0 => "без лимита",
        long bytes => FormatBytes(bytes)
    };

    private string UsedText => Upload is >= 0 && Download is >= 0
        ? FormatBytes((decimal)Upload.Value + Download.Value) : "нет данных";

    public string ExpiryText(DateTimeOffset now)
    {
        if (Expire == 0) return "Срок: бессрочно";
        if (Expire is null or < 0 || Expire > DateTimeOffset.MaxValue.ToUnixTimeSeconds())
            return "Срок: нет данных";
        DateTimeOffset expiry = DateTimeOffset.FromUnixTimeSeconds(Expire.Value);
        if (expiry <= now) return "Срок подписки истёк";
        int days = (int)Math.Ceiling((expiry - now).TotalDays);
        string unit = (days % 100 is >= 11 and <= 14) ? "дней"
            : (days % 10) switch { 1 => "день", 2 or 3 or 4 => "дня", _ => "дней" };
        return $"Осталось: {days} {unit} · до {expiry.ToLocalTime():dd.MM.yyyy}";
    }

    private static string FormatBytes(decimal bytes)
    {
        string[] units = ["Б", "КБ", "МБ", "ГБ", "ТБ", "ПБ", "ЭБ"];
        int unit = 0;
        while (bytes >= 1024 && unit < units.Length - 1)
        {
            bytes /= 1024;
            unit++;
        }
        return $"{bytes:0.##} {units[unit]}";
    }
}
