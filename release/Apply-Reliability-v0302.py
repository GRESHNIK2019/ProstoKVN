from pathlib import Path
root=Path(r"D:\VEGACRMP_DEV\tools\vega_vpn_client")
def edit(rel,changes):
    p=root/rel
    data=p.read_text(encoding="utf-8-sig")
    for i,(old,new) in enumerate(changes):
        if data.count(old)!=1:
            raise RuntimeError(f"{rel}: change {i}: expected once; found {data.count(old)}")
        data=data.replace(old,new)
    p.write_text(data,encoding="utf-8-sig")
    print("PATCHED",rel,len(changes))

edit("ProstoKVN/VpnCore.cs",[
    ('''    private bool proxyChanged;
    private object? oldEnable, oldServer, oldOverride;''',
    '''    private bool proxyChanged;'''),
    ('''            if (File.Exists(local)) return local;
            return Path.Combine("D:\\\\VEGACRMP_DEV\\\\tools\\\\vega_vpn_client", "core", "mihomo.exe");''',
     '''            return local;'''),
    ('''    private void EnableSystemProxy()
    {
        using var key = Registry.CurrentUser.OpenSubKey(@"Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings", writable: true);
        if (key == null) throw new InvalidOperationException("Не удалось открыть настройки системного прокси.");
        oldEnable = key.GetValue("ProxyEnable");
        oldServer = key.GetValue("ProxyServer");
        oldOverride = key.GetValue("ProxyOverride");
        proxyChanged = true;
        key.SetValue("ProxyServer", $"127.0.0.1:{MainPort}", RegistryValueKind.String);
        key.SetValue("ProxyOverride", "localhost;127.*;10.*;192.168.*;<local>", RegistryValueKind.String);
        key.SetValue("ProxyEnable", 1, RegistryValueKind.DWord);
        NotifyInternetSettings();
    }
    private void RestoreSystemProxy()
    {
        if (!proxyChanged) return;
        try
        {
            using var key = Registry.CurrentUser.OpenSubKey(@"Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings", writable: true);
            if (key != null)
            {
                RestoreValue(key, "ProxyEnable", oldEnable, RegistryValueKind.DWord);
                RestoreValue(key, "ProxyServer", oldServer, RegistryValueKind.String);
                RestoreValue(key, "ProxyOverride", oldOverride, RegistryValueKind.String);
                NotifyInternetSettings();
            }
        }
        catch { }
        proxyChanged = false;
    }
    private static void RestoreValue(RegistryKey key, string name, object? oldValue, RegistryValueKind kind)
    {
        if (oldValue == null) key.DeleteValue(name, false);
        else key.SetValue(name, oldValue, kind);
    }
    [System.Runtime.InteropServices.DllImport("wininet.dll", SetLastError = true)]
    private static extern bool InternetSetOption(IntPtr hInternet, int option, IntPtr buffer, int length);
    private static void NotifyInternetSettings()
    {
        InternetSetOption(IntPtr.Zero, 39, IntPtr.Zero, 0);
        InternetSetOption(IntPtr.Zero, 37, IntPtr.Zero, 0);
    }''',
    '''    private void EnableSystemProxy()
    {
        SystemProxyRecovery.Enable(MainPort);
        proxyChanged = true;
    }
    private void RestoreSystemProxy()
    {
        if (!proxyChanged) return;
        try
        {
            SystemProxyRecovery.RestoreIfOwned(MainPort);
            proxyChanged = false;
        }
        catch (Exception ex)
        {
            // Preserve recovery state for the next start instead of discarding it.
            OnLog?.Invoke("Не удалось восстановить системный прокси: " + ex.GetType().Name);
        }
    }''')
])
edit("ProstoKVN/App.xaml.cs",[
 ('''using System.Threading;
using System.Windows;''','''using System.Threading;
using System.Threading.Tasks;
using System.Windows;'''),
 ('''        base.OnStartup(e);''',
 '''        // Recover a proxy left by a previous crash, but never overwrite a proxy
        // subsequently configured by another application.
        try { SystemProxyRecovery.RecoverIfStale(VpnCore.MainPort); }
        catch (Exception) { /* Snapshot stays available for a later safe retry. */ }
        base.OnStartup(e);
        _ = Task.Run(GitHubUpdateService.CleanupOldStages);''')
])
edit("ProstoKVN/ModelsAndSubscription.cs",[
 ('''    public static List<RouteRule> LoadRules()
    {
        try { return JsonSerializer.Deserialize<List<RouteRule>>(File.ReadAllText(Path.Combine(Home, "routes.json")), JsonOptions) ?? new(); }
        catch { return new(); }
    }
    public static void SaveRules(IEnumerable<RouteRule> rules)
    {
        EnsureHome();
        File.WriteAllText(Path.Combine(Home, "routes.json"), JsonSerializer.Serialize(rules.ToList(), JsonOptions));
    }''',
 '''    private static T? ReadWithBackup<T>(string file)
    {
        foreach (string candidate in new[] { file, file + ".bak" })
        {
            try
            {
                if (!File.Exists(candidate) || new FileInfo(candidate).Length > 8_000_000) continue;
                var value = JsonSerializer.Deserialize<T>(File.ReadAllText(candidate), JsonOptions);
                if (value != null) return value;
            }
            catch (Exception ex) when (ex is IOException or JsonException or UnauthorizedAccessException) { }
        }
        return default;
    }

    private static void WriteAtomic(string file, string json)
    {
        EnsureHome();
        string temp = file + ".tmp-" + Guid.NewGuid().ToString("N");
        try
        {
            File.WriteAllText(temp, json, Encoding.UTF8);
            if (File.Exists(file))
            {
                // Keep the most recent valid snapshot and avoid copying corrupted JSON.
                try
                {
                    using var check = JsonDocument.Parse(File.ReadAllText(file));
                    File.Copy(file, file + ".bak", overwrite: true);
                }
                catch (JsonException) { }
            }
            File.Move(temp, file, overwrite: true);
        }
        finally { if (File.Exists(temp)) File.Delete(temp); }
    }
    public static List<RouteRule> LoadRules()
        => ReadWithBackup<List<RouteRule>>(Path.Combine(Home, "routes.json")) ?? new();

    public static void SaveRules(IEnumerable<RouteRule> rules)
        => WriteAtomic(Path.Combine(Home, "routes.json"),
            JsonSerializer.Serialize(rules.ToList(), JsonOptions));'''),
 ('''    public static AppSettings LoadSettings()
    {
        try { return JsonSerializer.Deserialize<AppSettings>(File.ReadAllText(Path.Combine(Home, "settings.json")), JsonOptions) ?? new(); }
        catch { return new(); }
    }
    public static void SaveSettings(AppSettings settings)
    {
        EnsureHome();
        File.WriteAllText(Path.Combine(Home, "settings.json"), JsonSerializer.Serialize(settings, JsonOptions));
    }''',
 '''    public static AppSettings LoadSettings()
        => ReadWithBackup<AppSettings>(Path.Combine(Home, "settings.json")) ?? new();

    public static void SaveSettings(AppSettings settings)
        => WriteAtomic(Path.Combine(Home, "settings.json"),
            JsonSerializer.Serialize(settings, JsonOptions));''')
])
edit("ProstoKVN/SubscriptionTransport.cs",[
 ('''using System.Net.Sockets;
using System.Threading.Tasks;''',
  '''using System.Net.Sockets;
using System.IO;
using System.Text;
using System.Threading.Tasks;'''),
 ('''    private static readonly HttpClient Direct = CreateDirect();''',
  '''    public const int MaxResponseBytes = 8 * 1024 * 1024;
    private static readonly HttpClient Direct = CreateDirect();'''),
 ('''        request.Headers.TryAddWithoutValidation("User-Agent", "ProstoKVN/0.28");
        using var response = await (vpn ? ThroughVpn : Direct).SendAsync(request);
        response.EnsureSuccessStatusCode();
        return await response.Content.ReadAsStringAsync();''',
 '''        request.Headers.TryAddWithoutValidation("User-Agent", "ProstoKVN/0.30.2");
        using var response = await (vpn ? ThroughVpn : Direct)
            .SendAsync(request, HttpCompletionOption.ResponseHeadersRead);
        response.EnsureSuccessStatusCode();
        if (response.Content.Headers.ContentLength > MaxResponseBytes)
            throw new InvalidOperationException("Подписка слишком большая (более 8 МБ).");
        using var source = await response.Content.ReadAsStreamAsync();
        using var buffer = new MemoryStream();
        byte[] block = new byte[32 * 1024];
        int read;
        while ((read = await source.ReadAsync(block)) > 0)
        {
            if (buffer.Length + read > MaxResponseBytes)
                throw new InvalidOperationException("Подписка слишком большая (более 8 МБ).");
            buffer.Write(block, 0, read);
        }
        return Encoding.UTF8.GetString(buffer.ToArray());''')
])
edit("ProstoKVN/GitHubUpdateService.cs",[
 ('''p => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))),''',
  '''p => Convert.ToHexString(SHA256.HashData(File.OpenRead(p))),'''),
 ('''    private static async Task DownloadAsync(string url, string destination,''',
 '''    /// <summary>
    /// Remove only completed update stages older than one day, or abandoned
    /// stages older than two weeks. Never touch an active update or other data.
    /// </summary>
    public static void CleanupOldStages()
    {
        string parent = Path.Combine(UserStore.Home, "updates");
        if (!Directory.Exists(parent)) return;
        try
        {
            foreach (string path in Directory.EnumerateDirectories(parent, "stage-*")
                         .OrderBy(x => x).Take(10))
            {
                try
                {
                    var dir = new DirectoryInfo(path);
                    if ((dir.Attributes & FileAttributes.ReparsePoint) != 0
                        || !Regex.IsMatch(dir.Name, @"^stage-[a-fA-F0-9]{32}$"))
                        continue;
                    string log = Path.Combine(path, "update-result.log");
                    DateTime created = dir.CreationTimeUtc;
                    DateTime now = DateTime.UtcNow;
                    if (created > now || now - created < TimeSpan.FromDays(1)) continue;
                    bool completed = File.Exists(log)
                        && new FileInfo(log).Length < 64_000
                        && File.ReadAllText(log).Contains("Updated ProstoKVN started.",
                            StringComparison.Ordinal);
                    if (completed || now - created > TimeSpan.FromDays(14))
                        dir.Delete(recursive: true);
                }
                catch (Exception ex) when (ex is IOException or UnauthorizedAccessException) { }
            }
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException) { }
    }

    private static async Task DownloadAsync(string url, string destination,''')
])
