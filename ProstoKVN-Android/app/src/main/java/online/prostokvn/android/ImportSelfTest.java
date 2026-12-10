package online.prostokvn.android;

import android.util.Base64;
import android.util.Log;
import org.json.JSONArray;
import org.json.JSONObject;
import java.nio.charset.StandardCharsets;

/** Test fixtures only. No URLs, credentials or user's saved subscription used. */
public final class ImportSelfTest {
    public static void run() throws Exception {
        final String key = "00000000-0000-0000-0000-000000000001";
        String xray = new JSONArray()
            .put(new JSONObject().put("remarks","Germany Test")
                .put("outbounds",new JSONArray()
                    .put(new JSONObject().put("protocol","vless").put("tag","proxy")
                        .put("settings",new JSONObject()
                            .put("vnext",new JSONArray()
                                .put(new JSONObject().put("address","eu-test.invalid")
                                    .put("port",443).put("users",new JSONArray()
                                        .put(new JSONObject().put("id",key))))))
                        .put("streamSettings",new JSONObject().put("network","tcp")
                            .put("security","reality")
                            .put("realitySettings",new JSONObject()
                                .put("serverName","cloud.invalid")
                                .put("publicKey","public-key-fixture"))))
                    .put(new JSONObject().put("protocol","freedom").put("tag","direct"))))
            .put(new JSONObject().put("remarks","France Test")
                .put("outbounds",new JSONArray()
                    .put(new JSONObject().put("protocol","trojan").put("tag","proxy")
                        .put("settings",new JSONObject().put("servers",new JSONArray()
                            .put(new JSONObject().put("address","fr-test.invalid")
                                .put("port",443).put("password","fixture-only")))))))
            .toString();
        Subscriptions.Result parsedXray = Subscriptions.parse(xray,"auto","Fixture");
        require(parsedXray.nodes.size()==2, "Xray JSON array with two client configurations");
        require(parsedXray.nodes.get(0).name.equals("Germany Test"), "Xray remarks retained");
        require("eu-test.invalid".equals(parsedXray.nodes.get(0).outbound.optString("server")),
            "Xray vnext server recognized");

        String sing = new JSONObject()
            .put("dns",new JSONObject().put("final","malicious-test"))
            .put("route",new JSONObject().put("final","direct"))
            .put("outbounds",new JSONArray()
                .put(new JSONObject().put("type","vless").put("tag","EU").put("server","sing-test.invalid")
                    .put("server_port",443).put("uuid",key)
                    .put("tls",new JSONObject().put("enabled",true)
                        .put("server_name","cdn.invalid")))
                .put(new JSONObject().put("type","direct").put("tag","direct")))
            .toString();
        Subscriptions.Result parsedSing=Subscriptions.parse(sing,"auto","Fixture");
        require(parsedSing.nodes.size()==1, "sing-box object");
        require(!parsedSing.nodes.get(0).outbound.has("dns"), "Foreign DNS not imported");

        String yaml="proxies:\n"
            +"  - name: YAML EU\n    type: vless\n    server: yaml-test.invalid\n"
            +"    port: 443\n    uuid: "+key+"\n";
        require(Subscriptions.parse(yaml,"auto","Fixture").nodes.size()==1,"Mihomo YAML");

        String raw="vless://"+key+"@eu-plain.invalid:443?security=tls&sni=cdn.invalid#NodeOne\n"
            +"vless://"+key+"@eu-second.invalid:443?security=tls#NodeTwo";
        String base64=Base64.encodeToString(raw.getBytes(StandardCharsets.UTF_8),Base64.NO_WRAP);
        require(Subscriptions.parse(base64,"auto","Fixture").nodes.size()==2,
            "Base64 share-link list");
        require(Subscriptions.parse(raw,"auto","Fixture").nodes.size()==2,
            "Plain share-link list");
        String lone=new JSONObject().put("protocol","vless")
            .put("settings",new JSONObject().put("vnext",new JSONArray()
                .put(new JSONObject().put("address","single.invalid").put("port",443)
                    .put("users",new JSONArray().put(new JSONObject().put("id",key)))))).toString();
        require(Subscriptions.parse(lone,"auto","Fixture").nodes.size()==1,
            "Single outbound JSON");
        String wrapped=new JSONObject().put("data",new JSONArray()
            .put(new JSONArray(xray).getJSONObject(0))).toString();
        require(Subscriptions.parse(wrapped,"auto","Fixture").nodes.size()==1,
            "Nested Xray config in JSON data envelope");
        boolean rejected=false;
        try { Subscriptions.parse("[[123,456]]","auto","Fixture"); }
        catch(IllegalArgumentException expected){rejected=true;}
        require(rejected, "Non-server JSON rejected");
        Log.i("ProstoKVNTest","ALL_IMPORT_FORMAT_FIXTURES_PASS");
    }
    private static void require(boolean ok,String name) {
        if(!ok)throw new IllegalStateException("Fixture failed: "+name);
        Log.i("ProstoKVNTest","PASS "+name);
    }
}
