using ProstoKVN;

public static class TransportTests
{
    public static void Run()
    {
        var auto = new ProxyNode
        {
            Name = "Авто выбор", Values = new()
            {
                ["type"] = "ss", ["server"] = "auto.example.test", ["port"] = 443,
                ["cipher"] = "chacha20-ietf-poly1305", ["password"] = "fixture"
            }
        };
        var autoConfig = SingBoxSidecar.BuildConfig(auto);
        var outbound = (Dictionary<string, object?>)((object[])autoConfig["outbounds"]!)[0];
        if (!Equals(outbound["domain_resolver"], "bootstrap") || !autoConfig.ContainsKey("dns"))
            throw new Exception("Hostname-based Shadowsocks must resolve its upstream outside TUN");
        auto.Values["server"] = "192.0.2.1";
        if (SingBoxSidecar.BuildConfig(auto).ContainsKey("dns"))
            throw new Exception("IP-based Shadowsocks must not require a bootstrap lookup");

        var fallback = new ProxyNode
        {
            Name = "YouTube", Values = new()
            {
                ["name"] = "YouTube", ["type"] = "socks5", ["server"] = "127.0.0.1", ["port"] = 18888
            }
        };
        auto.Values["name"] = auto.Name;
        var chosen = VpnCore.BuildConfig(new[] { fallback, auto }, Array.Empty<RouteRule>(),
            new AppSettings { Mode = "smart", SelectedNode = auto.Name }, useSingBoxSidecar: true);
        var profile = (Dictionary<string, object?>)chosen["profile"]!;
        var group = (Dictionary<string, object?>)((object[])chosen["proxy-groups"]!)[0];
        var proxies = (Dictionary<string, object?>[])chosen["proxies"]!;
        if (!Equals(profile["store-selected"], false) || !Equals(group["default-selected"], auto.Name)
            || !Equals(proxies[1]["port"], SingBoxSidecar.SocksPort))
            throw new Exception("A provider profile picked in the app replaces any previous core selection");

        var node = new ProxyNode { Name = "TEST", Values = new() {
            ["name"] = "TEST", ["type"] = "socks5", ["server"] = "127.0.0.1", ["port"] = 18888 } };
        foreach (var mode in new[] { "smart", "vpn", "direct" })
        {
            var settings = new AppSettings { Mode = mode, Tun = true, SelectedNode = "TEST" };
            var manual = new List<RouteRule> { new() { Domain = "example.com", Route = "VEGA", Manual = true } };
            var config = VpnCore.BuildConfig(new[] { node }, manual, settings, useXraySidecar: true);
            var rules = (List<string>)config["rules"]!;
            foreach (var process in new[] { "xray.exe", "sing-box.exe", "mihomo.exe" })
            {
                int bypass = rules.IndexOf("PROCESS-NAME," + process + ",DIRECT");
                if (bypass < 0 || bypass >= rules.FindIndex(r => r.StartsWith("MATCH,")))
                    throw new Exception("Transport can loop: " + process + " in " + mode);
            }
            if (rules[1] != "IN-NAME,vega-probe-vpn,VEGA")
                throw new Exception("Diagnostic VPN listener bypassed");
            if (mode == "vpn" && rules.Last() != "MATCH,VEGA")
                throw new Exception("User all-VPN traffic no longer uses VPN");
            Console.WriteLine("PASS Outer transport bypasses TUN recursion in " + mode + "; diagnostic VPN and user fallback retained");
        }
        Console.WriteLine("ALL_TRANSPORT_TESTS_PASS");
    }
}
