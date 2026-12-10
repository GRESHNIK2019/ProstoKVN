from pathlib import Path
p=Path(r"D:\VEGACRMP_DEV\tools\vega_vpn_client\ProstoKVN-Android\app\src\main\java\online\prostokvn\android\Subscriptions.java")
s=p.read_text(encoding="utf-8-sig")
s=s.replace("import org.json.JSONObject;", "import org.json.JSONObject;\nimport org.json.JSONTokener;", 1)
i=s.index("    public static Result parse(String text,String format,String source)throws Exception{")
s=s[:i]+r'''    /** A 3x-ui JSON subscription may be a JSON *array* of full Xray clients.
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
                    Node node=Node.fromConfig(entry,source);
                    if (node!=null) nodes.add(node);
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
                    Node node=Node.fromConfig(entry,source);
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
                Node node=Node.fromConfig(item,source);
                if(node!=null)nodes.add(node);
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
'''
p.write_text(s,encoding="utf-8")
print("PATCHED_JSON_ARRAY_AND_ENVELOPE_PARSER",len(s.splitlines()))
