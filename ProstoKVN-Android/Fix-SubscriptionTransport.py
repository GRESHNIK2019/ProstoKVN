from pathlib import Path
p=Path(r"D:\VEGACRMP_DEV\tools\vega_vpn_client\ProstoKVN-Android\app\src\main\java\online\prostokvn\android\Subscriptions.java")
s=p.read_text(encoding="utf-8-sig")
start=s.index("    private static String fetch(String url)throws Exception {")
end=s.index("    /** A 3x-ui JSON subscription",start)
update=r'''    /** Paste-friendly: standard HTTPS subscription or offline proxy links/config. */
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
        StringBuilder detected=new StringBuilder();
        String[] variants=new String[]{url};
        if("auto".equals(format) && url.contains("/sub/"))
            variants=new String[]{url,url.replaceFirst("/sub/","/json/")};
        else if("auto".equals(format) && url.contains("/json/"))
            variants=new String[]{url,url.replaceFirst("/json/","/sub/")};
        Exception last=null;
        for(String endpoint:variants){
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
                    if(unique.add(identity))combined.add(node);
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

'''
s=s[:start]+update+s[end:]
p.write_text(s,encoding="utf-8")
print("SUBSCRIPTION_LOAD_SUPPORTS_3X_UI_FALLBACK_AND_OFFLINE_IMPORT")
