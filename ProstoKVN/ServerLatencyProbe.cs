using System.Diagnostics;
using System.IO;
using System.Net;
using System.Net.Http;
using System.Net.Sockets;
using System.Text.Json;


namespace ProstoKVN;

public sealed record ServerLatencyResult(int? Milliseconds, DateTime MeasuredUtc, string Detail);

public sealed class ServerLatencyProbe
{
    private const string Target = "https://www.gstatic.com/generate_204";
    private static readonly SemaphoreSlim Slots = new(3);
    private readonly Func<ProxyNode, CancellationToken, Task<int?>> measure;

    public ServerLatencyProbe(Func<ProxyNode, CancellationToken, Task<int?>>? measure = null)
        => this.measure = measure ?? MeasureProfileAsync;

    public async Task<ServerLatencyResult> MeasureAsync(ProxyNode node, CancellationToken cancellation = default)
    {
        await Slots.WaitAsync(cancellation).ConfigureAwait(false);
        try
        {
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
            timeout.CancelAfter(TimeSpan.FromSeconds(18));
            int? milliseconds = await Task.Run(() => measure(node, timeout.Token), timeout.Token).ConfigureAwait(false);
            cancellation.ThrowIfCancellationRequested();
            return new(milliseconds, DateTime.UtcNow, milliseconds.HasValue
                ? "Медиана трёх HTTPS-запросов к www.gstatic.com через этот профиль после установки соединения."
                : "Проверочный сайт не вернул ожидаемый ответ через этот профиль.");
        }
        catch (OperationCanceledException) when (cancellation.IsCancellationRequested) { throw; }
        catch (Exception ex) when (ex is HttpRequestException or SocketException or IOException
            or OperationCanceledException or System.ComponentModel.Win32Exception or FormatException
            or InvalidOperationException or NotSupportedException or JsonException)
        {
            cancellation.ThrowIfCancellationRequested();
            return new(null, DateTime.UtcNow, "Не удалось получить HTTPS-ответ через этот профиль.");
        }
        finally { Slots.Release(); }
    }

    private static async Task<int?> MeasureProfileAsync(ProxyNode node, CancellationToken token)
    {
        // Use the same transport as Connect, with a private listener and no system routing changes.
        using var listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        int port = ((IPEndPoint)listener.LocalEndpoint).Port;
        string password = Guid.NewGuid().ToString("N");
        var directory = Directory.CreateTempSubdirectory("ProstoKVN-ping-");
        using var process = new Process();
        bool started = false;
        void Stop()
        {
            if (started && !process.HasExited)
            {
                process.Kill(entireProcessTree: true);
                process.WaitForExit(3000);
            }
        }
        void Cleanup()
        {
            try { Stop(); }
            finally { if (directory.Exists) directory.Delete(true); }
        }
        void OnExit(object? sender, EventArgs args)
        {
            try { Cleanup(); } catch { /* Windows is closing the application. */ }
        }
        AppDomain.CurrentDomain.ProcessExit += OnExit;
        try
        {
            string path = Path.Combine(directory.FullName, "config.json");
            var start = BuildStartInfo(node, port, password, path);
            token.ThrowIfCancellationRequested();
            listener.Stop();
            process.StartInfo = start;
            started = process.Start();
            if (!started) return null;
            process.BeginOutputReadLine();
            process.BeginErrorReadLine();
            while (!process.HasExited)
            {
                token.ThrowIfCancellationRequested();
                using var ready = new TcpClient();
                try { await ready.ConnectAsync(IPAddress.Loopback, port, token).ConfigureAwait(false); break; }
                catch (SocketException) { await Task.Delay(60, token).ConfigureAwait(false); }
            }
            if (process.HasExited) return null;
            File.Delete(path);
            var proxy = new WebProxy($"socks5://127.0.0.1:{port}") { Credentials = new NetworkCredential("probe", password) };
            using var client = new HttpClient(new SocketsHttpHandler
            {
                Proxy = proxy, UseProxy = true, AllowAutoRedirect = false, UseCookies = false
            });
            var samples = new int[3];
            // Warm up the tunnel and TLS session, then measure requests on that connection.
            for (int i = -1; i < samples.Length; i++)
            {
                var watch = Stopwatch.StartNew();
                using var response = await client.GetAsync(Target, HttpCompletionOption.ResponseHeadersRead, token).ConfigureAwait(false);
                if (response.StatusCode != HttpStatusCode.NoContent || process.HasExited) return null;
                if (i >= 0) samples[i] = (int)Math.Ceiling(watch.Elapsed.TotalMilliseconds);
            }
            Array.Sort(samples);
            return samples[1];
        }
        finally
        {
            try { Cleanup(); }
            finally { AppDomain.CurrentDomain.ProcessExit -= OnExit; }
        }
    }

    private static ProcessStartInfo BuildStartInfo(ProxyNode node, int port, string password, string path)
    {
        string directory = Path.GetDirectoryName(path)!;
        var engine = EngineSelector.Choose(node);
        var start = new ProcessStartInfo
        {
            WorkingDirectory = directory, UseShellExecute = false, CreateNoWindow = true,
            RedirectStandardOutput = true, RedirectStandardError = true
        };

        string config;
        switch (engine)
        {
            case TunnelEngine.Xray:
                start.FileName = XraySidecar.Executable;
                var xray = XraySidecar.BuildConfig(node.NativeXrayConfig!);
                var inbound = xray["inbounds"]![0]!;
                inbound["port"] = port;
                inbound["settings"] = JsonSerializer.SerializeToNode(new { auth = "password", accounts = new[] { new { user = "probe", pass = password } } });
                config = xray.ToJsonString();
                break;
            case TunnelEngine.SingBox:
                start.FileName = SingBoxSidecar.Executable;
                var singBox = JsonSerializer.SerializeToNode(SingBoxSidecar.BuildConfig(node, port))!;
                singBox["inbounds"]![0]!["users"] = JsonSerializer.SerializeToNode(new[] { new { username = "probe", password } });
                config = singBox.ToJsonString();
                break;
            default:
                start.FileName = VpnCore.CoreExecutable;
                var outbound = new Dictionary<string, object?>(node.Values) { ["name"] = "latency-egress" };
                config = JsonSerializer.Serialize(new Dictionary<string, object?>
                {
                    ["socks-port"] = port, ["allow-lan"] = false, ["mode"] = "rule",
                    ["authentication"] = new[] { "probe:" + password },
                    ["proxies"] = new[] { outbound }, ["rules"] = new[] { "MATCH,latency-egress" }
                });
                break;
        }
        File.WriteAllText(path, config);
        if (engine == TunnelEngine.Mihomo)
        {
            start.ArgumentList.Add("-d");
            start.ArgumentList.Add(directory);
            start.ArgumentList.Add("-f");
        }
        else
        {
            start.ArgumentList.Add("run");
            start.ArgumentList.Add("-c");
        }
        start.ArgumentList.Add(path);
        return start;
    }
}
