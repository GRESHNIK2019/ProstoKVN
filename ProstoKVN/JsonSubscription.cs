using System;
using System.Collections.Generic;
using System.Linq;
using System.Net.Http;
using System.Text.Json;
using System.Threading.Tasks;

namespace ProstoKVN;

public static class JsonSubscription
{
    // Keep validated HTTPS; SubscriptionTransport selects the VPN-bound listener when available.
    private static JsonElement Prop(JsonElement e, string name) => e.ValueKind == JsonValueKind.Object && e.TryGetProperty(name, out var v) ? v : default;
    private static string Str(JsonElement e, string name, string fallback = "") { var v = Prop(e, name); return v.ValueKind is JsonValueKind.String or JsonValueKind.Number ? v.ToString() : fallback; }
    private static bool Has(JsonElement e, string name) => Prop(e, name).ValueKind != JsonValueKind.Undefined;
    private static string? Nonempty(string? s) => string.IsNullOrWhiteSpace(s) ? null : s;
    public static async Task<List<ProxyNode>> LoadAsync(string url)
    {
        if (!Uri.TryCreate(url.Trim(), UriKind.Absolute, out var uri) || uri.Scheme != Uri.UriSchemeHttps)
            throw new InvalidOperationException("JSON-подписка должна быть по HTTPS.");
        string response = await SubscriptionTransport.GetStringAsync(uri.AbsoluteUri);
        return ParseContent(response);
    }

    public static List<ProxyNode> ParseContent(string response)
    {
        if (response.Length > UniversalSubscriptionParser.MaxResponseChars)
            throw new InvalidOperationException("JSON-подписка слишком большая.");
        using var doc = JsonDocument.Parse(response, new JsonDocumentOptions { MaxDepth = 40 });
        var root = doc.RootElement;
        IEnumerable<JsonElement> configurations = root.ValueKind == JsonValueKind.Array ? root.EnumerateArray().ToArray() : new[] { root };
        var list = new List<ProxyNode>();
        foreach (var config in configurations)
        {
            var outbounds = Prop(config, "outbounds");
            if (outbounds.ValueKind != JsonValueKind.Array)
            {
                if (Has(config, "protocol"))
                {
                    var single = ConvertOutbound(config, config);
                    if (single != null)
                    {
                        // Never pass third-party DNS, inbounds or routing to Xray.
                        single.NativeXrayConfig = JsonSerializer.Serialize(new { outbounds = new[] { config } });
                        list.Add(single);
                    }
                }
                continue;
            }
            var proxy = outbounds.EnumerateArray().FirstOrDefault(o => Str(o, "tag") == "proxy");
            if (proxy.ValueKind != JsonValueKind.Object) proxy = outbounds.EnumerateArray().FirstOrDefault(o => !new[] { "freedom", "blackhole", "dns" }.Contains(Str(o, "protocol")));
            if (proxy.ValueKind != JsonValueKind.Object) continue;
            var node = ConvertOutbound(config, proxy);
            if (node != null)
            {
                node.NativeXrayConfig = BuildNativeProfile(config, proxy);
                list.Add(node);
            }
        }
        var used = new HashSet<string>(StringComparer.Ordinal);
        foreach (var node in list)
        {
            string original = node.Name;
            int index = 1;
            while (!used.Add(node.Name)) node.Name = original + " #" + ++index;
            node.Values["name"] = node.Name;
        }
        return list;
    }
    private static string BuildNativeProfile(JsonElement config, JsonElement proxy)
    {
        var routing = Prop(config, "routing");
        var groups = Prop(routing, "balancers");
        var rules = Prop(routing, "rules");
        if (groups.ValueKind != JsonValueKind.Array || rules.ValueKind != JsonValueKind.Array)
            return JsonSerializer.Serialize(new { outbounds = new[] { proxy } });

        var defaultRule = rules.EnumerateArray().LastOrDefault(r =>
            !Has(r, "inboundTag") && Str(r, "network") is "" or "tcp,udp" or "udp,tcp"
            && r.EnumerateObject().All(p => p.Name is "type" or "network" or "balancerTag")
            && groups.EnumerateArray().Any(g => Str(g, "tag") == Str(r, "balancerTag") && Has(r, "balancerTag")));
        if (defaultRule.ValueKind != JsonValueKind.Object)
            return JsonSerializer.Serialize(new { outbounds = new[] { proxy } });

        var outbounds = Prop(config, "outbounds").EnumerateArray().Where(o =>
            Str(o, "protocol") is "vless" or "vmess" or "trojan" or "shadowsocks" or "hysteria" or "loopback").ToArray();
        var loopTags = outbounds.Where(o => Str(o, "protocol") == "loopback")
            .Select(o => Str(Prop(o, "settings"), "inboundTag")).Where(t => t.Length > 0).ToHashSet();
        var loopRules = rules.EnumerateArray().Where(r => Prop(r, "inboundTag").ValueKind == JsonValueKind.Array
            && Prop(r, "inboundTag").GetArrayLength() > 0
            && Prop(r, "inboundTag").EnumerateArray().All(t => t.ValueKind == JsonValueKind.String && loopTags.Contains(t.GetString()!))
            && r.EnumerateObject().All(p => p.Name is "type" or "network" or "inboundTag" or "balancerTag" or "outboundTag"));
        var result = new Dictionary<string, object?> {
            ["outbounds"] = outbounds, ["routing"] = new { balancers = groups, rules = loopRules.Append(defaultRule) }
        };
        foreach (string key in new[] { "observatory", "burstObservatory" })
            if (Prop(config, key).ValueKind == JsonValueKind.Object) result[key] = Prop(config, key);
        return JsonSerializer.Serialize(result);
    }

    private static ProxyNode? ConvertOutbound(JsonElement config, JsonElement outbound)
    {
        var settings = Prop(outbound, "settings");
        var stream = Prop(outbound, "streamSettings");
        string protocol = Str(outbound, "protocol");
        // Standard Xray configs keep endpoints in settings.vnext / settings.servers.
        var endpointArray = Prop(settings, protocol is "vless" or "vmess"
            ? "vnext" : "servers");
        var endpoint = endpointArray.ValueKind == JsonValueKind.Array
            && endpointArray.GetArrayLength() > 0 ? endpointArray[0] : default;
        var users = Prop(endpoint, "users");
        var firstUser = users.ValueKind == JsonValueKind.Array
            && users.GetArrayLength() > 0 ? users[0] : default;
        string server = Str(settings, "address", Str(endpoint, "address"));
        int.TryParse(Str(settings, "port", Str(endpoint, "port")), out int port);
        if (protocol == "hysteria") protocol = "hysteria2";
        if (protocol is not ("vless" or "vmess" or "trojan" or "shadowsocks" or "hysteria2")) return null;
        if (string.IsNullOrWhiteSpace(server) || port <= 0) return null;
        var name = Nonempty(Str(config, "remarks")) ?? protocol.ToUpperInvariant() + " " + server;
        var n = new ProxyNode { Name = name, Values = new() { ["name"] = name, ["type"] = protocol == "shadowsocks" ? "ss" : protocol, ["server"] = server, ["port"] = port } };
        if (protocol is "vless" or "vmess")
        {
            n.Values["uuid"] = Str(settings, "id", Str(firstUser, "id"));
            n.Values["udp"] = true;
            if (protocol == "vless")
            {
                n.Values["packet-encoding"] = "xudp";
                if (Nonempty(Str(settings, "flow", Str(firstUser, "flow"))) is string flow) n.Values["flow"] = flow;
            }
            else
            {
                n.Values["alterId"] = int.TryParse(Str(firstUser, "alterId"), out int aid) ? aid : 0;
                n.Values["cipher"] = Str(firstUser, "security", "auto");
            }
        }
        else if (protocol == "hysteria2")
        {
            var hy = Prop(stream, "hysteriaSettings");
            n.Values["password"] = Str(hy, "auth");
            var tls = Prop(stream, "tlsSettings");
            n.Values["sni"] = Str(tls, "serverName", server);
            var alpn = Prop(tls, "alpn");
            if (alpn.ValueKind == JsonValueKind.Array) n.Values["alpn"] = alpn.EnumerateArray().Select(x => x.ToString()).ToArray();
        }
        else if (protocol == "trojan")
            n.Values["password"] = Str(settings, "password", Str(endpoint, "password"));
        else if (protocol == "shadowsocks")
        {
            n.Values["cipher"] = Str(settings, "method", Str(endpoint, "method"));
            n.Values["password"] = Str(settings, "password", Str(endpoint, "password"));
        }
        string security = Str(stream, "security");
        if (security is "tls" or "reality" && protocol is "vless" or "vmess" or "trojan")
        {
            n.Values["tls"] = true;
            var tls = Prop(stream, security == "reality" ? "realitySettings" : "tlsSettings");
            if (Nonempty(Str(tls, "serverName")) is string sni) n.Values["servername"] = sni;
            if (Nonempty(Str(tls, "fingerprint")) is string fp) n.Values["client-fingerprint"] = fp;
            if (security == "reality")
            {
                var reality = new Dictionary<string, object?> { ["public-key"] = Str(tls, "publicKey"), ["short-id"] = Str(tls, "shortId") };
                if (Nonempty(Str(tls, "mldsa65Verify")) is string mldsa) reality["mldsa65-verify"] = mldsa;
                n.Values["reality-opts"] = reality;
            }
            else
            {
                var alpns = Prop(tls, "alpn");
                if (alpns.ValueKind == JsonValueKind.Array) n.Values["alpn"] = alpns.EnumerateArray().Select(x => x.ToString()).ToArray();
            }
        }
        string network = Str(stream, "network", "tcp");
        if (protocol == "hysteria2") n.Values["network"] = "hysteria";
        if (network is "ws" or "grpc" or "xhttp")
        {
            n.Values["network"] = network;
            if (network == "ws")
            {
                var w = Prop(stream, "wsSettings");
                var host = Str(w, "host");
                if (string.IsNullOrWhiteSpace(host)) host = Str(Prop(w, "headers"), "Host");
                n.Values["ws-opts"] = new Dictionary<string, object?> { ["path"] = Str(w, "path", "/"), ["headers"] = new Dictionary<string, string> { ["Host"] = host } };
            }
            else if (network == "grpc")
            {
                var g = Prop(stream, "grpcSettings");
                n.Values["grpc-opts"] = new Dictionary<string, object?> { ["grpc-service-name"] = Str(g, "serviceName") };
            }
            else
            {
                var x = Prop(stream, "xhttpSettings");
                var opt = new Dictionary<string, object?> { ["path"] = Str(x, "path", "/"), ["host"] = Str(x, "host"), ["mode"] = Str(x, "mode", "auto") };
                if (Has(x, "xPaddingBytes")) opt["x-padding-bytes"] = Str(x, "xPaddingBytes");
                n.Values["xhttp-opts"] = opt;
            }
        }
        return n;
    }
}
