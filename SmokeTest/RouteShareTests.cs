using System.IO;
using System.Text;
using System.Text.Json;
using ProstoKVN;

static class RouteShareTests
{
    public static void Run()
    {
        var input = new RouteRule[]
        {
            new() { Domain = "desktopcommander.app", Label = "Работа", Manual = true, Route = "VEGA", PreferredNode = "private-node" },
            new() { Domain = "domain-exact:desktopcommander.app", Manual = true, Route = "REJECT", MyRuleEnabled = false },
            new() { Domain = "203.0.113.10", Manual = true, BypassTun = true },
            new() { Domain = "process-name:browser.exe", MyRuleEnabled = true },
            new() { Domain = @"process-path:C:\Users\private-user\app.exe", Manual = true },
            new() { Domain = "learned.example" }
        };
        var export = RouteShare.Export(input);
        string json = Encoding.UTF8.GetString(export.Data);
        Check(export.Count == 4 && export.Skipped == 1 && !json.Contains("private-") && !json.Contains("learned.example"));
        var incoming = RouteShare.Read(new MemoryStream(export.Data));
        Check(incoming.Count == 4 && incoming.All(r => r.Manual && r.PreferredNode == ""));
        Check(incoming.Any(r => r.Domain == "desktopcommander.app" && r.Label == "Работа" && r.Route == "VEGA"));
        Check(incoming.Any(r => r.Domain == "domain-exact:desktopcommander.app" && !r.IncludedInMine && r.Route == "REJECT"));
        Check(incoming.Any(r => r.Domain == "203.0.113.10" && r.BypassTun));
        Check(incoming.Any(r => r.Domain == "process-name:browser.exe" && r.IncludedInMine));
        var existing = new[] { new RouteRule { Domain = "DESKTOPCOMMANDER.APP.", Route = "DIRECT", Manual = true } };
        var plan = RouteShare.PlanImport(existing, incoming.Concat(incoming));
        Check(plan.Added.Count == 3 && plan.Skipped == 5 && existing[0].Route == "DIRECT");
        Check(RouteShare.PlanImport(existing.Concat(plan.Added), incoming).Added.Count == 0);
        Reject("[]");
        Reject(json.Replace("\"version\": 1", "\"version\": 2"));
        Reject(json.Replace("\"VEGA\"", "\"INVALID\""));
        Reject(json.Replace("browser.exe", "browser.exe,REJECT"));
        Reject(new string(' ', 2 * 1024 * 1024 + 1));
        Console.WriteLine("ALL_ROUTE_SHARE_TESTS_PASS");
    }

    private static void Reject(string json)
    {
        try { RouteShare.Read(new MemoryStream(Encoding.UTF8.GetBytes(json))); }
        catch (Exception e) when (e is InvalidDataException or JsonException) { return; }
        throw new Exception("Invalid route file was accepted.");
    }

    private static void Check(bool ok) { if (!ok) throw new Exception("Route share assertion failed."); }
}
