package online.prostokvn.android;

import org.json.JSONArray;
import org.json.JSONObject;
import java.util.Locale;

/** Strict conversion of additional sing-box 1.14 proxy protocols.
 * Only outbound server configuration is imported: no third-party DNS, routes,
 * inbound listeners, remote scripts, or client executable configuration.
 */
public final class ProtocolNormalizer {
    private ProtocolNormalizer() {}

    private static String str(JSONObject o, String key) {
        return o == null ? "" : o.optString(key, "").trim();
    }
    private static String first(JSONObject o, String... keys) {
        for(String key: keys) {
            String value = str(o,key);
            if(!value.isEmpty()) return value;
        }
        return "";
    }
    private static void transfer(JSONObject from, JSONObject to, String key) throws Exception {
        if(from!=null && from.has(key) && !from.isNull(key))
            to.put(key,from.get(key));
    }
    private static void fromAliases(JSONObject source,JSONObject target,String destination,String... names)
        throws Exception {
        for(String name:names) {
            if(source!=null && source.has(name) && !source.isNull(name)) {
                target.put(destination,source.get(name));return;
            }
        }
    }
    private static boolean validPort(int port){return port>0&&port<=65535;}
    private static double mbps(String value) {
        if(value==null||value.isBlank()) return 0;
        try {
            String trimmed=value.trim().toLowerCase(Locale.ROOT);
            if(trimmed.endsWith("mbps"))
                trimmed=trimmed.substring(0,trimmed.length()-4).trim();
            double n=Double.parseDouble(trimmed);
            return Double.isFinite(n)&&n>0&&n<=100000?n:0;
        }catch(Exception ignored){return 0;}
    }

    private static boolean validRateWithUnits(String rate) {
        // Official sing-box accepts e.g. 1 Gbps, 640 KBps, 100 Mbps.
        return rate!=null && rate.matches(
            "^[0-9]+(?:\\.[0-9]+)?\\s+(?:bps|Bps|Kbps|KBps|Mbps|MBps|Gbps|GBps|Tbps|TBps)$");
    }

    /** For Hysteria v1 the up/down values are required, not optional. */
    public static void convertHysteriaBandwidth(JSONObject input,JSONObject outbound,boolean required)
        throws Exception {
        String up=first(input,"up_mbps","up-mbps","upmbps","up");
        String down=first(input,"down_mbps","down-mbps","downmbps","down");
        double upRate=mbps(up);
        double downRate=mbps(down);
        boolean validUp=upRate>0;
        boolean validDown=downRate>0;
        if(validUp)outbound.put("up_mbps",upRate);
        else if(validRateWithUnits(up)){outbound.put("up",up);validUp=true;}
        if(validDown)outbound.put("down_mbps",downRate);
        else if(validRateWithUnits(down)){outbound.put("down",down);validDown=true;}
        if(required && (!validUp||!validDown))
            throw new IllegalArgumentException("Hysteria 1 требует up/down (Mbps, Gbps и др.).");
    }

    public static void commonTls(JSONObject item, JSONObject outbound) throws Exception {
        JSONObject inputTls=item.optJSONObject("tls");
        JSONObject tls=new JSONObject().put("enabled",true);
        if(inputTls!=null){
            fromAliases(inputTls,tls,"server_name","server_name","server-name","servername");
            transfer(inputTls,tls,"alpn");
            transfer(inputTls,tls,"insecure");
            transfer(inputTls,tls,"utls");
            transfer(inputTls,tls,"reality");
            transfer(inputTls,tls,"certificate");
            transfer(inputTls,tls,"certificate_sha256");
            transfer(inputTls,tls,"certificate_public_key_sha256");
        }
        String sni=first(item,"sni","server-name","servername","server_name","peer");
        if(!sni.isEmpty())tls.put("server_name",sni);
        if(item.optBoolean("skip-cert-verify",false))tls.put("insecure",true);
        outbound.put("tls",tls);
    }

    public static Node tryConvert(JSONObject item,String source) throws Exception {
        String type=first(item,"type","protocol").toLowerCase(Locale.ROOT);
        if(type.equals("hy")||type.equals("hysteria1"))type="hysteria";
        if(type.equals("socks5")||type.equals("socks4"))type="socks";
        if(!type.equals("hysteria") && !type.equals("anytls")
            && !type.equals("socks") && !type.equals("http")
            && !type.equals("snell")) return null;

        JSONObject settings=item.optJSONObject("settings");
        JSONObject endpoint=settings==null?item:settings;
        JSONArray servers=endpoint.optJSONArray("servers");
        if(servers!=null&&servers.length()>0) endpoint=servers.optJSONObject(0);
        if(endpoint==null)return null;
        String server=first(endpoint,"server","address");
        int port=endpoint.optInt("server_port",endpoint.optInt("port",0));
        if(server.isBlank()||!validPort(port))return null;
        String label=first(item,"name","tag","remarks");
        if(label.isBlank())label=type.toUpperCase(Locale.ROOT)+" "+server;
        JSONObject out=new JSONObject()
            .put("tag","proxy").put("type",type).put("server",server).put("server_port",port);

        switch(type) {
            case "hysteria": {
                String auth=first(endpoint,"auth-str","auth_str","auth-string");
                if(!auth.isEmpty())out.put("auth_str",auth);
                else {
                    auth=first(endpoint,"auth");
                    if(!auth.isEmpty())out.put("auth",auth);
                    else return null;
                }
                convertHysteriaBandwidth(endpoint,out,true);
                String obfs=first(endpoint,"obfs","obfs-password");
                if(!obfs.isEmpty())out.put("obfs",obfs);
                fromAliases(endpoint,out,"network","network");
                commonTls(item,out);
                break;
            }
            case "anytls": {
                String password=first(endpoint,"password");
                if(password.isEmpty())return null;
                out.put("password",password);
                fromAliases(endpoint,out,"idle_session_check_interval","idle_session_check_interval");
                fromAliases(endpoint,out,"idle_session_timeout","idle_session_timeout");
                fromAliases(endpoint,out,"min_idle_session","min_idle_session");
                commonTls(item,out);
                break;
            }
            case "socks": {
                String version=first(item,"version");
                if(version.isBlank()) version=first(item,"type").equalsIgnoreCase("socks4")?"4":"5";
                if(!version.equals("4")&&!version.equals("4a")&&!version.equals("5"))
                    version="5";
                out.put("version",version);
                fromAliases(endpoint,out,"username","username","user");
                transfer(endpoint,out,"password");
                fromAliases(endpoint,out,"network","network");
                break;
            }
            case "http": {
                fromAliases(endpoint,out,"username","username","user");
                transfer(endpoint,out,"password");
                fromAliases(item,out,"path","path");
                transfer(item,out,"headers");
                if(item.optBoolean("tls",false)||item.optJSONObject("tls")!=null)
                    commonTls(item,out);
                break;
            }
            case "snell": {
                String psk=first(endpoint,"psk");
                int version=item.optInt("version",4);
                if(psk.isEmpty()||(version!=4&&version!=6))return null;
                out.put("psk",psk).put("version",version);
                fromAliases(endpoint,out,"userkey","userkey");
                fromAliases(endpoint,out,"mode","mode");
                fromAliases(endpoint,out,"obfs_mode","obfs_mode");
                fromAliases(endpoint,out,"obfs_host","obfs_host");
                break;
            }
        }
        return new Node(label,source,out);
    }

    public static void augmentHysteria2(JSONObject item,JSONObject out) throws Exception {
        convertHysteriaBandwidth(item,out,false);
        fromAliases(item,out,"server_ports","server_ports","ports-list","ports");
        fromAliases(item,out,"hop_interval","hop_interval","hop-interval");
        fromAliases(item,out,"bbr_profile","bbr_profile");
        JSONObject obfs=item.optJSONObject("obfs");
        if(obfs!=null) {
            String type=first(obfs,"type","mode");
            if(type.equals("salamander")||type.equals("gecko")) {
                String password=first(obfs,"password");
                if(!password.isEmpty()) {
                    JSONObject safe=new JSONObject().put("type",type).put("password",password);
                    fromAliases(obfs,safe,"min_packet_size","min_packet_size");
                    fromAliases(obfs,safe,"max_packet_size","max_packet_size");
                    out.put("obfs",safe);
                }
            }
        }else {
            String mode=first(item,"obfs");
            String password=first(item,"obfs-password","obfs_password");
            if((mode.equals("salamander")||mode.equals("gecko"))&&!password.isEmpty())
                out.put("obfs",new JSONObject().put("type",mode).put("password",password));
        }
    }

    public static void augmentTuic(JSONObject item,JSONObject out) throws Exception {
        fromAliases(item,out,"udp_relay_mode","udp_relay_mode","udp-relay-mode");
        fromAliases(item,out,"zero_rtt_handshake","zero_rtt_handshake","reduce-rtt");
        fromAliases(item,out,"heartbeat","heartbeat","heartbeat-interval");
    }
}
