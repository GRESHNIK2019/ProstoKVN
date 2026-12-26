using System.Net;
using System.Net.Http;
using System.Text;
using ProstoKVN;

public static class ConnectionVerificationTests
{
    private sealed class StubHandler(Func<HttpRequestMessage, HttpResponseMessage> handler)
        : HttpMessageHandler
    {
        protected override Task<HttpResponseMessage> SendAsync(
            HttpRequestMessage request, CancellationToken cancellationToken) =>
            Task.FromResult(handler(request));
    }

    private sealed class AsyncHandler(Func<HttpRequestMessage, CancellationToken, Task<HttpResponseMessage>> handler) : HttpMessageHandler
    {
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
            => handler(request, cancellationToken);
    }

    private static HttpClient Client(Func<HttpRequestMessage, HttpResponseMessage> f) =>
        new(new StubHandler(f)) { Timeout = TimeSpan.FromSeconds(1) };

    private static HttpResponseMessage Exit(string country, string ip) =>
        new(HttpStatusCode.OK)
        {
            Content = new StringContent(
                $"{{\"country\":\"{country}\",\"ip\":\"{ip}\"}}",
                Encoding.UTF8, "application/json")
        };

    private static HttpResponseMessage Http(int code) =>
        new((HttpStatusCode)code) { Content = new StringContent("") };

    private static void Check(bool value, string label)
    {
        if (!value) throw new Exception("Connection verification test failed: " + label);
        Console.WriteLine("PASS " + label);
    }

    public static async Task RunAsync()
    {
        const string directIp = "198.51.100.12";
        const string vpnIp = "203.0.113.13";
        using (var direct = Client(_ => Exit("RU", directIp)))
        using (var vpn = Client(_ => Exit("DE", vpnIp)))
        {
            var answer = await ConnectionVerifier.VerifyAsync(vpn, direct,
                () => Task.CompletedTask);
            Check(answer.Verified && answer.VpnCountry == "DE"
                && answer.DirectCountry == "RU",
                "Verified different exit IPs via DIRECT RU and VPN DE");
        }
        using (var direct = Client(_ => Exit("RU", directIp)))
        using (var vpn = Client(req =>
        {
            if (req.RequestUri!.Host.Contains("ipinfo.io"))
                return Http(403); // Egress-IP check blocked, tunnel still healthy.
            return Http(204);
        }))
        {
            var answer = await ConnectionVerifier.VerifyAsync(vpn, direct,
                () => Task.CompletedTask);
            Check(answer.Verified && answer.Detail.Contains("204"),
                "Fallback 204 is accepted despite HTTP 403 from IP-info service");
        }
        using (var direct = Client(_ => Exit("RU", directIp)))
        using (var vpn = Client(_ => Http(403)))
        {
            var answer = await ConnectionVerifier.VerifyAsync(vpn, direct,
                () => Task.CompletedTask);
            Check(!answer.Verified && answer.Detail.Contains("трёх"),
                "Three failed VPN-path probes remain unverified");
        }
        using (var direct = Client(_ => Exit("RU", directIp)))
        using (var vpn = Client(_ => Exit("RU", directIp)))
        {
            var answer = await ConnectionVerifier.VerifyAsync(vpn, direct,
                () => Task.CompletedTask);
            Check(!answer.Verified && answer.Detail.Contains("совпадает"),
                "Direct/VPN identical public IP is not a false success");
        }
        int attempts = 0;
        using (var direct = Client(_ => Exit("RU", directIp)))
        using (var vpn = Client(req =>
        {
            if (req.RequestUri!.Host.Contains("ipinfo.io"))
                return ++attempts == 1 ? Http(503) : Exit("DE", vpnIp);
            return Http(403);
        }))
        {
            var answer = await ConnectionVerifier.VerifyAsync(vpn, direct,
                () => Task.CompletedTask);
            Check(answer.Verified && attempts == 2,
                "Startup transient recovers automatically on second attempt");
        }
        int quickRequests = 0;
        using (var direct = Client(_ => Http(503)))
        using (var vpn = Client(_ => { quickRequests++; return Http(503); }))
        {
            var answer = await ConnectionVerifier.VerifyAsync(vpn, direct,
                () => throw new InvalidOperationException("Quick check must not retry."), quick: true);
            Check(!answer.Verified && quickRequests == 2 && answer.Detail.Contains("в фоне"),
                "Quick check makes one pass and defers retries");
        }
        using (var direct = Client(_ => Exit("RU", directIp)))
        using (var vpn = Client(req => req.RequestUri!.Host == "ipinfo.io" ? Exit("RU", directIp) : Http(204)))
        {
            var answer = await ConnectionVerifier.VerifyAsync(vpn, direct, null, quick: true);
            Check(!answer.Verified && answer.Detail.Contains("совпадает"),
                "Quick fallback cannot override a matching public IP");
        }
        var fallbackStarted = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        bool lookupObservedFallback = false;
        using (var direct = Client(_ => Exit("RU", directIp)))
        using (var vpn = new HttpClient(new AsyncHandler(async (req, cancellation) =>
        {
            if (req.RequestUri!.Host != "ipinfo.io")
            {
                fallbackStarted.TrySetResult();
                return Http(204);
            }
            await fallbackStarted.Task.WaitAsync(cancellation);
            lookupObservedFallback = true;
            return Http(503);
        })) { Timeout = TimeSpan.FromSeconds(1) })
        {
            var answer = await ConnectionVerifier.VerifyAsync(vpn, direct, null, quick: true);
            Check(answer.Verified && lookupObservedFallback, "Quick check starts the HTTPS fallback alongside the IP lookup");
        }
        Console.WriteLine("ALL_CONNECTION_VERIFICATION_TESTS_PASS");
    }
}
