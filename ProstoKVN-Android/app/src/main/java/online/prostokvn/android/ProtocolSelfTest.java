package online.prostokvn.android;

import android.content.Context;
import android.util.Log;
import org.json.JSONArray;
import org.json.JSONObject;
import io.nekohasekai.libbox.Libbox;
import io.nekohasekai.libbox.SetupOptions;
import java.util.ArrayList;
import java.util.List;

/** Offline verification on the actual phone; never connects to servers. */
public final class ProtocolSelfTest {
    private static void require(boolean ok,String label) {
        if(!ok)throw new IllegalStateException("TEST FAILED: "+label);
        Log.i("ProstoKVNProtocol","PASS "+label);
    }
    private static Node from(String json) throws Exception {
        Node node=Node.fromConfig(new JSONObject(json),"Fixture");
        require(node!=null,"Convert "+new JSONObject(json).optString("type","?"));
        return node;
    }
    private static void validateNative(Node node) throws Exception {
        String config=VpnConfig.build(node,new ArrayList<>());
        // Native check validates that the generated fields match libbox 1.14.3.
        Libbox.checkConfig(config);
        Log.i("ProstoKVNProtocol","CORE_OK "+node.outbound.optString("type"));
    }
    public static void run(Context context) throws Exception {
        SetupOptions opts=new SetupOptions();
        opts.setBasePath(context.getFilesDir().getAbsolutePath());
        opts.setWorkingPath(context.getFilesDir().getAbsolutePath());
        opts.setTempPath(context.getCacheDir().getAbsolutePath());
        opts.setFixAndroidStack(true);
        opts.setAppVersion("test");
        opts.setAppMarketingVersion("test");
        Libbox.setup(opts);

        Node hysteria=from("""
            {"name":"Hysteria One","type":"hysteria","server":"hy1.invalid",
             "port":443,"auth-str":"test-auth",
             "up":35,"down":80,"obfs":"simple-obfs",
             "sni":"example.invalid","skip-cert-verify":true}
            """);
        require(hysteria.outbound.optString("auth_str").equals("test-auth")
            && hysteria.outbound.optDouble("up_mbps")==35
            && hysteria.outbound.optDouble("down_mbps")==80,
            "Hysteria 1 credentials and bandwidth");
        validateNative(hysteria);
        Node highBandwidth=from("""
            {"name":"Hysteria Gbps","type":"hysteria","server":"hy1.invalid",
             "port":443,"auth-str":"fixture","up":"1 Gbps","down":"640 KBps",
             "sni":"hy1.invalid"}
            """);
        require(highBandwidth.outbound.optString("up").equals("1 Gbps")
            && highBandwidth.outbound.optString("down").equals("640 KBps"),
            "Official sing-box Hysteria bandwidth units preserved");
        validateNative(highBandwidth);

        Node hysteria2=from("""
            {"name":"Hysteria Two","type":"hysteria2","server":"hy2.invalid",
             "port":8443,"password":"sample-pass",
             "obfs":"salamander","obfs-password":"sample-obfs",
             "sni":"hy2.invalid","up":44,"down":77}
            """);
        require(hysteria2.outbound.optJSONObject("obfs")!=null
            && hysteria2.outbound.optJSONObject("obfs").optString("type").equals("salamander")
            && hysteria2.outbound.optDouble("up_mbps")==44,
            "Hysteria 2 Salamander obfuscation and bandwidth");
        validateNative(hysteria2);

        Node hyLink=Node.fromLink(
            "hysteria://auth-example@hy1.invalid:443?upmbps=80&downmbps=120&peer=hy1.invalid#HY1",
            "Fixture");
        require(hyLink!=null&&hyLink.outbound.optString("type").equals("hysteria"),
            "Hysteria share link");
        validateNative(hyLink);

        Node hy2Link=Node.fromLink(
            "hy2://password@hy2.invalid:443?obfs=salamander&obfs-password=test&sni=hy2.invalid#HY2",
            "Fixture");
        require(hy2Link!=null&&hy2Link.outbound.optJSONObject("obfs")!=null,
            "Hysteria 2 share link obfuscation");
        validateNative(hy2Link);

        String yaml="""
            proxies:
              - name: HY1 YAML
                type: hysteria
                server: hy1.invalid
                port: 443
                auth-str: sample-auth
                up: 100
                down: 200
                sni: example.invalid
              - name: HY2 YAML
                type: hysteria2
                server: hy2.invalid
                port: 443
                password: test-secret
                obfs: salamander
                obfs-password: test-obfs
            """;
        Subscriptions.Result parsed=Subscriptions.parse(yaml,"auto","Fixture");
        require(parsed.nodes.size()==2,"Mihomo YAML both Hysteria generations");
        validateNative(parsed.nodes.get(0));
        validateNative(parsed.nodes.get(1));
        String partiallyInvalid="""
            proxies:
              - name: Invalid Hysteria
                type: hysteria
                server: bad.invalid
                port: 443
                auth-str: fixture
              - name: Valid Trojan
                type: trojan
                server: trojan.invalid
                port: 443
                password: fixture
            """;
        Subscriptions.Result surviving=Subscriptions.parse(partiallyInvalid,"auto","Fixture");
        require(surviving.nodes.size()==1
            && surviving.nodes.get(0).outbound.optString("type").equals("trojan"),
            "Invalid Hysteria entry cannot discard healthy subscription nodes");

        Node anytls=from("""
            {"name":"AnyTLS","type":"anytls","server":"tls.invalid","port":443,
             "password":"test-password","sni":"tls.invalid"}
            """);
        validateNative(anytls);
        Node anytlsLink=Node.fromLink(
            "anytls://fixture-pass@tls.invalid:443?sni=tls.invalid#AnyTLS",
            "Fixture");
        require(anytlsLink!=null
            && "anytls".equals(anytlsLink.outbound.optString("type")),
            "AnyTLS subscription share link");
        validateNative(anytlsLink);
        Node tuic=from("""
            {"name":"TUIC","type":"tuic","server":"tuic.invalid","port":443,
             "uuid":"00000000-0000-0000-0000-000000000001",
             "password":"test-pass","sni":"tuic.invalid"}
            """);
        validateNative(tuic);
        Node socks=from("""
            {"name":"SOCKS5","type":"socks5","server":"socks.invalid","port":1080,
             "username":"fixture","password":"secret"}
            """);
        validateNative(socks);
        Node socksLink=Node.fromLink(
            "socks5://test-user:test-pass@socks.invalid:1080#SOCKS5",
            "Fixture");
        require(socksLink!=null
            && "socks".equals(socksLink.outbound.optString("type")),
            "SOCKS5 subscription share link");
        validateNative(socksLink);
        Node http=from("""
            {"name":"HTTP CONNECT","type":"http","server":"proxy.invalid","port":8080,
             "username":"fixture","password":"secret"}
            """);
        validateNative(http);
        Node snell=from("""
            {"name":"Snell","type":"snell","server":"snell.invalid","port":443,
             "psk":"1234567890123456","version":4}
            """);
        validateNative(snell);
        Node vless=from("""
            {"name":"VLESS","type":"vless","server":"vless.invalid","port":443,
             "uuid":"00000000-0000-0000-0000-000000000001",
             "tls":{"enabled":true,"server_name":"vless.invalid"}}
            """);
        validateNative(vless);
        Node trojan=from("""
            {"name":"Trojan","type":"trojan","server":"trojan.invalid","port":443,
             "password":"test-pass","sni":"trojan.invalid"}
            """);
        validateNative(trojan);
        Node shadowsocks=from("""
            {"name":"SS","type":"ss","server":"ss.invalid","port":8388,
             "password":"fixture","cipher":"aes-128-gcm"}
            """);
        validateNative(shadowsocks);
        Node vmess=from("""
            {"name":"VMess","type":"vmess","server":"vmess.invalid","port":443,
             "uuid":"00000000-0000-0000-0000-000000000001","tls":true}
            """);
        validateNative(vmess);

        String unsupported="""
            {"proxies":[{"type":"wireguard","name":"test",
              "server":"unsupported.invalid","port":443}]}
            """;
        boolean rejected=false;
        try{Subscriptions.parse(unsupported,"auto","Fixture");}
        catch(IllegalArgumentException expected){rejected=true;}
        require(rejected,"Unsupported multi-device protocols are rejected, not misrepresented");
        Log.i("ProstoKVNProtocol","ALL_PROTOCOL_FIXTURES_PASS");
    }
}
