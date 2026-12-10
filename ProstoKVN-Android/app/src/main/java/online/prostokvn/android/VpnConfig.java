package online.prostokvn.android;

import org.json.JSONArray;
import org.json.JSONObject;
import java.util.List;

/**
 * Generates a minimal, trusted sing-box config from one selected server.
 * Never evaluates imported client-side routing, DNS, experimental APIs or scripts.
 */
public final class VpnConfig {
    public static String build(Node selected,List<String> directDomains)throws Exception {
        if(selected==null||selected.outbound==null)
            throw new IllegalArgumentException("Сервер не выбран");
        JSONObject outbound=new JSONObject(selected.outbound.toString());
        outbound.put("tag","proxy");
        JSONObject config=new JSONObject();
        config.put("log",new JSONObject().put("level","warn").put("timestamp",true));
        config.put("dns",new JSONObject()
            .put("servers",new JSONArray().put(new JSONObject()
                .put("tag","remote").put("type","udp").put("server","1.1.1.1")
                .put("server_port",53).put("detour","proxy")))
            .put("final","remote").put("strategy","prefer_ipv4"));
        JSONObject tun=new JSONObject()
            .put("type","tun").put("tag","tun-in")
            .put("interface_name","tun0")
            .put("address",new JSONArray().put("172.19.0.1/30")
                .put("fdfe:dcba:9876::1/126"))
            .put("mtu",1400).put("auto_route",true)
            .put("strict_route",true).put("stack","system");
        config.put("inbounds",new JSONArray().put(tun));
        config.put("outbounds",new JSONArray().put(outbound).put(
            new JSONObject().put("type","direct").put("tag","direct")));
        JSONArray rules=new JSONArray().put(new JSONObject().put("action","sniff"));
        for(String name:directDomains){
            String domain=name.trim().toLowerCase(java.util.Locale.ROOT);
            if(domain.isBlank()||domain.length()>255||domain.matches(".*[^a-z0-9.\\-].*"))
                continue;
            rules.put(new JSONObject().put("domain_suffix",new JSONArray().put(domain))
                .put("action","route").put("outbound","direct"));
        }
        config.put("route",new JSONObject()
            .put("auto_detect_interface",true)
            .put("final","proxy")
            .put("rules",rules));
        return config.toString();
    }
}
