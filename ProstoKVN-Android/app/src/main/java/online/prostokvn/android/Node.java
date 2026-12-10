package online.prostokvn.android;

import android.net.Uri;
import android.util.Base64;
import org.json.JSONArray;
import org.json.JSONObject;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;

public final class Node {
    public String name, source;
    public JSONObject outbound;
    public Node(String name, String source, JSONObject outbound) {
        this.name=name; this.source=source; this.outbound=outbound;
    }
    public String label() { return source + " · " + name; }
    public JSONObject toJson() throws Exception {
        JSONObject j=new JSONObject(); j.put("name",name);j.put("source",source);
        j.put("outbound",outbound);return j;
    }
    public static Node fromSaved(JSONObject data) {
        return new Node(data.optString("name"), data.optString("source"), data.optJSONObject("outbound"));
    }
    private static String get(JSONObject o,String key) { return o==null?"":o.optString(key,""); }
    private static void copy(JSONObject in,JSONObject out,String from,String to) throws Exception {
        if(in!=null && in.has(from) && !in.isNull(from))out.put(to,in.get(from));
    }
    public static Node fromConfig(JSONObject item,String source) throws Exception {
        Node extended=ProtocolNormalizer.tryConvert(item,source);
        if(extended!=null) return extended;
        String type=item.optString("type",item.optString("protocol","")).toLowerCase(Locale.ROOT);
        if(type.equals("shadowsocks"))type="shadowsocks";
        if(type.equals("ss"))type="shadowsocks";
        if(type.equals("hy2"))type="hysteria2";
        if(!Arrays.asList("vless","vmess","trojan","shadowsocks","hysteria2","tuic").contains(type))
            return null;
        String name=item.optString("name",item.optString("tag",type.toUpperCase(Locale.ROOT)));
        JSONObject endpoint=item;
        JSONObject settings=item.optJSONObject("settings");
        if(settings!=null){
            JSONArray endpoints=settings.optJSONArray("vnext");
            if(endpoints==null)endpoints=settings.optJSONArray("servers");
            if(endpoints!=null && endpoints.length()>0)endpoint=endpoints.optJSONObject(0);
            else endpoint=settings;
        }
        String server=endpoint.optString("server",endpoint.optString("address",""));
        int port=endpoint.optInt("server_port",endpoint.optInt("port",0));
        if(server.isBlank()||port<1||port>65535)return null;
        JSONObject out=new JSONObject().put("type",type).put("tag","proxy").put("server",server).put("server_port",port);
        copy(endpoint,out,"uuid","uuid");
        copy(endpoint,out,"password","password");
        copy(endpoint,out,"flow","flow");
        copy(endpoint,out,"alter_id","alter_id");
        copy(endpoint,out,"alterId","alter_id");
        copy(endpoint,out,"method","method");
        copy(endpoint,out,"cipher","method");
        if(settings!=null) {
            copy(settings,out,"password","password");
            copy(settings,out,"method","method");
            JSONArray users=endpoint.optJSONArray("users");
            if(users!=null&&users.length()>0){
                JSONObject user=users.optJSONObject(0);
                copy(user,out,"id","uuid"); copy(user,out,"flow","flow");
                copy(user,out,"alterId","alter_id");
                copy(user,out,"security","security");
            }
        }
        if(type.equals("vmess")) {
            if(!out.has("uuid"))copy(item,out,"id","uuid");
            if(!out.has("alter_id"))out.put("alter_id",0);
            if(!out.has("security"))out.put("security","auto");
        }
        if(type.equals("shadowsocks")&&!out.has("method"))out.put("method","aes-128-gcm");
        copy(item,out,"congestion_control","congestion_control");
        if(type.equals("hysteria2")) ProtocolNormalizer.augmentHysteria2(item,out);
        if(type.equals("tuic")) ProtocolNormalizer.augmentTuic(item,out);
        JSONObject existingTls=item.optJSONObject("tls");
        JSONObject stream=item.optJSONObject("streamSettings");
        JSONObject oldReality=stream==null?null:stream.optJSONObject("realitySettings");
        String tlsServer=item.optString("sni",item.optString("servername",item.optString("server-name","")));
        if(tlsServer.isBlank()&&existingTls!=null)tlsServer=existingTls.optString("server_name","");
        if(tlsServer.isBlank()&&stream!=null) {
            JSONObject tlsSettings=stream.optJSONObject("tlsSettings");
            if(tlsSettings!=null)tlsServer=tlsSettings.optString("serverName","");
            if(tlsServer.isBlank()&&oldReality!=null)tlsServer=oldReality.optString("serverName","");
        }
        boolean secured= type.equals("hysteria2")||type.equals("tuic")||type.equals("trojan")
            ||item.optBoolean("tls",false)||existingTls!=null
            ||(stream!=null&&!"none".equals(stream.optString("security","none")));
        if(secured){
            JSONObject tls=new JSONObject().put("enabled",true);
            if(!tlsServer.isBlank())tls.put("server_name",tlsServer);
            if(existingTls!=null){
                copy(existingTls,tls,"alpn","alpn"); copy(existingTls,tls,"insecure","insecure");
                copy(existingTls,tls,"utls","utls");copy(existingTls,tls,"reality","reality");
            }
            if(item.optBoolean("skip-cert-verify",false))tls.put("insecure",true);
            String fingerprint=item.optString("client-fingerprint",item.optString("fingerprint",""));
            if(!fingerprint.isBlank())tls.put("utls",new JSONObject().put("enabled",true).put("fingerprint",fingerprint));
            JSONObject reality=item.optJSONObject("reality-opts");
            if(reality!=null){
                tls.put("reality",new JSONObject().put("enabled",true)
                    .put("public_key",reality.optString("public-key"))
                    .put("short_id",reality.optString("short-id","")));
            }
            if(oldReality!=null)
                tls.put("reality",new JSONObject().put("enabled",true)
                    .put("public_key",oldReality.optString("publicKey"))
                    .put("short_id",oldReality.optString("shortId","")));
            out.put("tls",tls);
        }
        JSONObject transport=item.optJSONObject("transport");
        JSONObject ws=item.optJSONObject("ws-opts");
        JSONObject grpc=item.optJSONObject("grpc-opts");
        String network=item.optString("network","");
        if(stream!=null&&!stream.optString("network","").isBlank())network=stream.optString("network");
        if(transport==null&&network.equals("ws")){
            transport=new JSONObject().put("type","ws");
            JSONObject opts=ws!=null?ws:(stream!=null?stream.optJSONObject("wsSettings"):null);
            if(opts!=null){
                transport.put("path",opts.optString("path","/"));
                if(opts.optJSONObject("headers")!=null)transport.put("headers",opts.getJSONObject("headers"));
            }
        }else if(transport==null&&network.equals("grpc")){
            transport=new JSONObject().put("type","grpc");
            JSONObject opts=grpc!=null?grpc:(stream!=null?stream.optJSONObject("grpcSettings"):null);
            if(opts!=null)transport.put("service_name",opts.optString("grpc-service-name",opts.optString("serviceName","")));
        }
        if(transport!=null && Arrays.asList("ws","grpc","http","httpupgrade").contains(transport.optString("type")))
            out.put("transport",transport);
        // Hysteria2 obfuscation is normalized above. Never forward an
        // untrusted arbitrary obfs object to the core.
        if(type.equals("hysteria2") && !out.has("obfs"))
            ProtocolNormalizer.augmentHysteria2(item,out);
        return new Node(name,source,out);
    }
    private static String decode(String s){
        return URLDecoder.decode(s, StandardCharsets.UTF_8);
    }
    public static Node fromLink(String link,String source) throws Exception{
        if(link.startsWith("vmess://")){
            String data=link.substring(8).split("#")[0];
            byte[] decoded=Base64.decode(data,Base64.URL_SAFE|Base64.NO_WRAP);
            JSONObject json=new JSONObject(new String(decoded,StandardCharsets.UTF_8));
            JSONObject o=new JSONObject().put("type","vmess")
                .put("name",json.optString("ps","VMess"))
                .put("server",json.optString("add"))
                .put("port",json.optInt("port",443))
                .put("uuid",json.optString("id"))
                .put("alterId",json.optInt("aid",0));
            if(json.optString("tls","").equals("tls"))o.put("tls",true);
            o.put("sni",json.optString("sni",json.optString("host","")));
            o.put("network",json.optString("net",""));
            if(json.optString("net","").equals("ws"))
                o.put("ws-opts",new JSONObject().put("path",json.optString("path","/"))
                    .put("headers",new JSONObject().put("Host",json.optString("host",""))));
            return fromConfig(o,source);
        }
        Uri uri=Uri.parse(link);
        String scheme=uri.getScheme()==null?"":uri.getScheme().toLowerCase(Locale.ROOT);
        if(!Arrays.asList("vless","trojan","hy2","hysteria2","hysteria",
            "hysteria1","ss","tuic","anytls","socks","socks5","socks4","http","https","snell")
            .contains(scheme))return null;
        if(scheme.equals("ss")&&uri.getHost()==null)return null;
        String normalizedType=scheme.equals("ss")?"shadowsocks":
            scheme.equals("hy2")?"hysteria2":scheme.equals("hysteria1")?"hysteria":
            scheme.equals("socks5")||scheme.equals("socks4")?"socks":
            scheme.equals("https")?"http":scheme;
        JSONObject o=new JSONObject().put("type",normalizedType);
        o.put("server",uri.getHost());o.put("port",uri.getPort());
        o.put("name",uri.getFragment()==null?scheme.toUpperCase(Locale.ROOT):decode(uri.getFragment()));
        String user=uri.getUserInfo()==null?"":decode(uri.getUserInfo());
        if(scheme.equals("vless"))o.put("uuid",user);
        else if(scheme.equals("hysteria")||scheme.equals("hysteria1"))
            o.put("auth_str",user);
        else if(scheme.equals("socks")||scheme.equals("socks5")
            ||scheme.equals("socks4")||scheme.equals("http")||scheme.equals("https")){
            String[] credentials=user.split(":",2);
            if(credentials.length>0&&!credentials[0].isEmpty())o.put("username",credentials[0]);
            if(credentials.length>1)o.put("password",credentials[1]);
            if(scheme.equals("socks4"))o.put("version","4");
            if(scheme.equals("https"))o.put("tls",true);
        }
        else if(scheme.equals("ss")){
            String[] auth=user.split(":",2);
            if(auth.length==2){o.put("method",auth[0]);o.put("password",auth[1]);}
            else {
                try {
                    String clear=new String(Base64.decode(user,Base64.URL_SAFE|Base64.NO_WRAP),StandardCharsets.UTF_8);
                    String[] parts=clear.split(":",2);
                    if(parts.length==2){o.put("method",parts[0]);o.put("password",parts[1]);}
                } catch(Exception ignored){}
            }
        } else o.put("password",user);
        String security=uri.getQueryParameter("security");
        String sni=uri.getQueryParameter("sni");
        if(sni==null)sni=uri.getQueryParameter("peer");
        if(sni!=null)o.put("sni",sni);
        if(security!=null&&!security.equals("none"))o.put("tls",true);
        if(scheme.equals("hysteria2")||scheme.equals("hy2")
            ||scheme.equals("hysteria")||scheme.equals("hysteria1")
            ||scheme.equals("anytls")||scheme.equals("trojan")||scheme.equals("tuic"))
            o.put("tls",true);
        if(scheme.equals("hysteria")||scheme.equals("hysteria1")){
            String up=uri.getQueryParameter("upmbps");
            if(up==null)up=uri.getQueryParameter("up");
            String down=uri.getQueryParameter("downmbps");
            if(down==null)down=uri.getQueryParameter("down");
            if(up!=null)o.put("up_mbps",up);
            if(down!=null)o.put("down_mbps",down);
            String obfs=uri.getQueryParameter("obfs");
            if(obfs!=null)o.put("obfs",obfs);
        }
        if(scheme.equals("hysteria2")||scheme.equals("hy2")){
            String obfs=uri.getQueryParameter("obfs");
            String password=uri.getQueryParameter("obfs-password");
            if(password==null)password=uri.getQueryParameter("obfsPassword");
            if(obfs!=null)o.put("obfs",obfs);
            if(password!=null)o.put("obfs-password",password);
            String up=uri.getQueryParameter("upmbps");
            String down=uri.getQueryParameter("downmbps");
            if(up!=null)o.put("up_mbps",up);
            if(down!=null)o.put("down_mbps",down);
        }
        String fp=uri.getQueryParameter("fp");if(fp!=null)o.put("client-fingerprint",fp);
        if("reality".equals(security)){
            JSONObject opts=new JSONObject().put("public-key",uri.getQueryParameter("pbk"))
                .put("short-id",uri.getQueryParameter("sid")==null?"":uri.getQueryParameter("sid"));
            o.put("reality-opts",opts);
        }
        String network=uri.getQueryParameter("type");if(network!=null)o.put("network",network);
        if("ws".equals(network)){
            JSONObject ws=new JSONObject().put("path",uri.getQueryParameter("path")==null?"/":uri.getQueryParameter("path"));
            if(uri.getQueryParameter("host")!=null)
                ws.put("headers",new JSONObject().put("Host",uri.getQueryParameter("host")));
            o.put("ws-opts",ws);
        }
        if("grpc".equals(network))
            o.put("grpc-opts",new JSONObject().put("grpc-service-name",uri.getQueryParameter("serviceName")==null?"":uri.getQueryParameter("serviceName")));
        String flow=uri.getQueryParameter("flow");if(flow!=null)o.put("flow",flow);
        return fromConfig(o,source);
    }
}
