package online.prostokvn.android;

import android.util.Base64;
import org.json.JSONArray;
import org.json.JSONObject;
import org.json.JSONTokener;
import org.yaml.snakeyaml.Yaml;
import org.yaml.snakeyaml.LoaderOptions;
import org.yaml.snakeyaml.constructor.SafeConstructor;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Base64.Decoder;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/** Decode server entries only. Ignore externally supplied DNS and routes. */
public final class Subscriptions {
    public static final class Profile {
        public String id,name,url,format,detected;
        public ArrayList<Node> nodes=new ArrayList<>();
        public Profile(String name,String url,String format){
            this.id=java.util.UUID.randomUUID().toString();
            this.name=name;this.url=url;this.format=format;this.detected="—";
        }
        public JSONObject toJson()throws Exception{
            JSONObject j=new JSONObject().put("id",id).put("name",name).put("url",url)
                .put("format",format).put("detected",detected);
            JSONArray items=new JSONArray();
            for(Node n:nodes)items.put(n.toJson());
            j.put("nodes",items);return j;
        }
        public static Profile fromJson(JSONObject data)throws Exception{
            Profile p=new Profile(data.optString("name"),data.optString("url"),
                    data.optString("format","auto"));
            p.id=data.optString("id",p.id);p.detected=data.optString("detected","—");
            JSONArray array=data.optJSONArray("nodes");
            if(array!=null)for(int i=0;i<array.length()&&i<200;i++){
                JSONObject item=array.optJSONObject(i);
                if(item!=null)p.nodes.add(Node.fromSaved(item));
            }
            return p;
        }
        @Override public String toString(){return name+" · "+nodes.size()+" серверов · "+detected;}
    }
    public static final class Result {
        public final ArrayList<Node> nodes;
        public final String format;
        Result(ArrayList<Node> nodes,String format){this.nodes=nodes;this.format=format;}
    }
    public static void validateUrl(String raw)throws Exception{
        URL url=new URL(raw);
        if(!"https".equalsIgnoreCase(url.getProtocol())||url.getHost().isBlank()
            ||url.getUserInfo()!=null||raw.contains("#")||raw.length()>4096)
            throw new IllegalArgumentException("Требуется HTTPS-ссылка подписки");
    }
    /** Paste-friendly: standard HTTPS subscription or offline proxy links/config. */
    public static void validateInput(String input) throws Exception {
        if(input==null||input.isBlank()||input.length()>2_000_000)
            throw new IllegalArgumentException("Вставь ссылку или конфигурацию.");
        String text=input.strip();
        if(text.startsWith("https://")){validateUrl(text);return;}
        if(text.startsWith("http://"))
            throw new IllegalArgumentException("Подписка должна использовать HTTPS.");
        if(text.contains("://") || text.startsWith("{") || text.startsWith("[")
            || text.startsWith("proxies:") || text.matches("(?s)[A-Za-z0-9+/=\\s_-]+"))
            return;
        throw new IllegalArgumentException("Неподдерживаемая ссылка или конфигурация.");
    }

    /** Follow at most 3 HTTPS redirects. Reject downgrades and oversized responses. */
    private static String fetch(String url) throws Exception {
        validateUrl(url);
        String current=url;
        for(int redirects=0;redirects<=3;redirects++) {
            HttpURLConnection c=(HttpURLConnection)new URL(current).openConnection();
            c.setConnectTimeout(14000);c.setReadTimeout(18000);
            c.setInstanceFollowRedirects(false);
            c.setRequestProperty("User-Agent","v2rayNG/1.10 ProstoKVN-Android/0.1.3");
            c.setRequestProperty("Accept","application/json, text/plain, */*");
            try {
                int status=c.getResponseCode();
                if(status==301||status==302||status==303||status==307||status==308) {
                    String location=c.getHeaderField("Location");
                    if(location==null||location.isBlank()||redirects>=3)
                        throw new java.io.IOException("Некорректное перенаправление подписки");
                    URL target=new URL(new URL(current),location);
                    // Never send a secret subscription path to a different host.
                    if(!"https".equalsIgnoreCase(target.getProtocol()) ||
                        !target.getHost().equalsIgnoreCase(new URL(current).getHost()))
                        throw new java.io.IOException("Подписка перенаправляет на другой домен");
                    current=target.toExternalForm();
                    continue;
                }
                if(status<200||status>=300)
                    throw new java.io.IOException("HTTPS "+status);
                int length=c.getContentLength();
                if(length>2_000_000)
                    throw new java.io.IOException("Подписка слишком большая");
                ByteArrayOutputStream memory=new ByteArrayOutputStream();
                try(InputStream stream=c.getInputStream()) {
                    byte[] chunk=new byte[8192];int n,total=0;
                    while((n=stream.read(chunk))!=-1) {
                        total+=n;
                        if(total>2_000_000)throw new java.io.IOException("Подписка слишком большая");
                        memory.write(chunk,0,n);
                    }
                }
                return memory.toString(StandardCharsets.UTF_8);
            }finally{c.disconnect();}
        }
        throw new java.io.IOException("Слишком много перенаправлений");
    }

    /** Multiple 3x-ui endpoints are independent: a failed /sub must not block /json. */
    public static Result load(String input,String format,String source)throws Exception {
        validateInput(input);
        String url=input.strip();
        if(!url.startsWith("https://")) return parse(url,format,source);
        ArrayList<Node> combined=new ArrayList<>();
        HashSet<String> unique=new HashSet<>();
        HashSet<String> primaryEndpoints=new HashSet<>();
        StringBuilder detected=new StringBuilder();
        String[] variants=new String[]{url};
        if("auto".equals(format) && url.contains("/sub/"))
            variants=new String[]{url.replaceFirst("/sub/","/json/"),url};
        else if("auto".equals(format) && url.contains("/json/"))
            variants=new String[]{url,url.replaceFirst("/json/","/sub/")};
        Exception last=null;
        for(int endpointIndex=0;endpointIndex<variants.length;endpointIndex++){
            String endpoint=variants[endpointIndex];
            try {
                String body=fetch(endpoint);
                Result parsed=parse(body,format,source);
                if(detected.indexOf(parsed.format)<0){
                    if(detected.length()>0)detected.append(" + ");
                    detected.append(parsed.format);
                }
                for(Node node:parsed.nodes) {
                    JSONObject o=node.outbound;
                    String identity=o.optString("type")+"|"+o.optString("server")
                        +"|"+o.optInt("server_port")+"|"+o.optString("uuid")
                        +"|"+o.optString("password")+"|"+o.optString("auth_str");
                    // Prefer the detailed Xray JSON representation from 3x-ui.
                    // Its Base64 mirror must not add duplicate endpoints, even
                    // when URI and JSON encode optional credentials differently.
                    String proxyEndpoint=o.optString("type")+"|"+
                        o.optString("server").toLowerCase(Locale.ROOT)+"|"+
                        o.optInt("server_port");
                    if(endpointIndex>0 && primaryEndpoints.contains(proxyEndpoint))
                        continue;
                    if(unique.add(identity)) {
                        combined.add(node);
                        if(endpointIndex==0)primaryEndpoints.add(proxyEndpoint);
                    }
                    if(combined.size()>=500)break;
                }
            }catch(Exception e){last=e;}
        }
        if(combined.isEmpty()) {
            if(last instanceof java.net.UnknownHostException)
                throw new java.io.IOException("Не удаётся определить адрес сервера. Проверь DNS/VPN.",last);
            if(last instanceof javax.net.ssl.SSLException)
                throw new java.io.IOException("Ошибка защищённого соединения HTTPS.",last);
            if(last instanceof java.net.SocketTimeoutException)
                throw new java.io.IOException("Сервер подписки не отвечает вовремя.",last);
            if(last instanceof java.io.IOException)throw last;
            throw new java.io.IOException("Не удалось импортировать подписку: " +
                (last==null?"пустой ответ":last.getClass().getSimpleName()),last);
        }
        return new Result(combined,detected.toString());
    }

    /** A 3x-ui JSON subscription may be a JSON *array* of full Xray clients.
     * Accept arrays, single clients, and Mihomo/sing-box objects as data only.
     * Never import foreign DNS, rules, app routes, scripts or local listeners. */
    private static Result parseJson(String body, String requested, String source) throws Exception {
        Object parsed = new JSONTokener(body).nextValue();
        if (!(parsed instanceof JSONObject) && !(parsed instanceof JSONArray))
            throw new IllegalArgumentException("Ожидался JSON-объект или массив.");
        JSONArray documents = parsed instanceof JSONArray
            ? (JSONArray)parsed : new JSONArray().put(parsed);
        ArrayList<Node> nodes = new ArrayList<>();
        String detected = requested.equals("auto") ? "xray" : requested;
        int visited = 0;
        for (int index=0; index<documents.length() && visited<600 && nodes.size()<500; index++) {
            JSONObject config = documents.optJSONObject(index);
            if (config == null) continue;
            JSONArray proxies = config.optJSONArray("proxies");
            if (proxies != null) {
                detected = "mihomo";
                for (int j=0; j<proxies.length() && nodes.size()<500; j++) {
                    JSONObject entry=proxies.optJSONObject(j);
                    if (entry==null) continue;
                    visited++;
                    try {
                        Node node=Node.fromConfig(entry,source);
                        if (node!=null) nodes.add(node);
                    }catch(IllegalArgumentException unsupportedParameters) {
                        // One incomplete proxy must not discard other valid nodes.
                    }
                }
                continue;
            }
            JSONArray outbounds = config.optJSONArray("outbounds");
            if (outbounds != null) {
                boolean xray = false;
                for (int j=0; j<outbounds.length(); j++) {
                    JSONObject entry=outbounds.optJSONObject(j);
                    if (entry!=null && entry.has("protocol")) { xray=true;break; }
                }
                if (!xray) detected="singbox";
                // Full Xray client JSON has one selected 'proxy' outbound and
                // extra direct/blackhole/DNS outbounds. A subscription array
                // may contain one such full client config for each server.
                boolean selectedXray=false;
                for (int j=0; j<outbounds.length() && nodes.size()<500; j++) {
                    JSONObject entry=outbounds.optJSONObject(j);
                    if (entry==null) continue;
                    visited++;
                    Node node;
                    try { node=Node.fromConfig(entry,source); }
                    catch(IllegalArgumentException unsupportedParameters) { continue; }
                    if (node==null)continue;
                    if (xray) {
                        if (selectedXray) continue;
                        selectedXray=true;
                        String remark=config.optString("remarks",config.optString("name",""));
                        if (!remark.isBlank()) node.name=remark;
                    }
                    nodes.add(node);
                }
                continue;
            }
            // Some panels respond with a bare outbound or nested JSON data.
            if (config.has("type") || config.has("protocol")) {
                visited++;
                Node node=Node.fromConfig(config,source);
                if (node!=null) {
                    detected=config.has("protocol")?"xray":detected;
                    nodes.add(node);
                }
                continue;
            }
            Object nested=config.opt("config");
            if (nested==null) nested=config.opt("configs");
            if (nested==null) nested=config.opt("data");
            if (nested instanceof JSONObject || nested instanceof JSONArray) {
                Result result=parseJson(nested.toString(),requested,source);
                for (Node node:result.nodes) if(nodes.size()<500) nodes.add(node);
                if(detected.equals("xray"))detected=result.format.equals("sing-box JSON")?"singbox":
                    result.format.equals("Mihomo YAML")?"mihomo":"xray";
            }
        }
        if (nodes.isEmpty())
            throw new IllegalArgumentException("В JSON нет совместимых прокси-серверов.");
        return new Result(nodes, detected.equals("mihomo")?"Mihomo JSON":
            detected.equals("singbox")?"sing-box JSON":"Xray JSON");
    }

    public static Result parse(String text,String format,String source)throws Exception {
        if(text==null||text.isBlank()||text.length()>2_000_000)
            throw new IllegalArgumentException("Подписка пуста или слишком большая.");
        String body=text.strip();
        String detected=format;
        if("auto".equals(format)){
            if(body.startsWith("{") || body.startsWith("[")) detected="json";
            else if(body.contains("proxies:")||body.startsWith("---")) detected="mihomo";
            else detected="base64";
        }
        if(detected.equals("json") || detected.equals("singbox") || detected.equals("xray")
            || (detected.equals("mihomo") && (body.startsWith("{") || body.startsWith("["))))
            return parseJson(body,detected,source);

        ArrayList<Node> nodes=new ArrayList<>();
        if(detected.equals("mihomo")){
            Object obj=new Yaml(new SafeConstructor(new LoaderOptions())).load(body);
            if(!(obj instanceof Map))throw new IllegalArgumentException("Нет YAML proxies.");
            Object items=((Map<?,?>)obj).get("proxies");
            if(!(items instanceof List))throw new IllegalArgumentException("Нет YAML proxies.");
            for(Object entry:(List<?>)items){
                if(!(entry instanceof Map))continue;
                JSONObject item=new JSONObject((Map<?,?>)entry);
                try {
                    Node node=Node.fromConfig(item,source);
                    if(node!=null)nodes.add(node);
                }catch(IllegalArgumentException unsupportedParameters) {
                    // Skip invalid Hysteria or other malformed entry.
                }
                if(nodes.size()>=500)break;
            }
        }else{
            if(!body.contains("://")){
                try {
                    body=new String(Base64.decode(body.replaceAll("\\s+",""),Base64.DEFAULT),
                        StandardCharsets.UTF_8);
                }catch(Exception invalid){
                    throw new IllegalArgumentException("Некорректная Base64-подписка.");
                }
            }
            // Some endpoints wrap the Base64 body in several lines.
            if(body.startsWith("{") || body.startsWith("["))
                return parseJson(body,"auto",source);
            for(String line:body.split("\\r?\\n")){
                line=line.trim();
                if(line.isEmpty())continue;
                try {
                    Node node=Node.fromLink(line,source);
                    if(node!=null)nodes.add(node);
                }catch(Exception ignored){
                    // Ignore one malformed share link without discarding
                    // other working nodes from the same subscription.
                }
                if(nodes.size()>=500)break;
            }
        }
        if(nodes.isEmpty())
            throw new IllegalArgumentException("В подписке нет совместимых серверов.");
        return new Result(nodes, detected.equals("base64")?"Base64 / V2Ray":"Mihomo YAML");
    }
}
