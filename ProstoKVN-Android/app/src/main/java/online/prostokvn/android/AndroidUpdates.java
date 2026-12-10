package online.prostokvn.android;

import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.provider.Settings;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Locale;

public final class AndroidUpdates {
    private static final String RELEASE_API =
        "https://api.github.com/repos/GRESHNIK2019/ProstoKVN/releases?per_page=30";
    public static final class Release {
        public String version,tag,apkUrl,shaUrl,digest;
    }
    private static String read(String url,int maxBytes)throws Exception{
        URL address=new URL(url);
        if(!"https".equals(address.getProtocol()))throw new IllegalArgumentException("HTTPS required");
        HttpURLConnection conn=(HttpURLConnection)address.openConnection();
        conn.setConnectTimeout(12000);conn.setReadTimeout(24000);
        conn.setRequestProperty("Accept","application/vnd.github+json");
        conn.setRequestProperty("User-Agent","ProstoKVN-Android");
        try{
            if(conn.getResponseCode()!=200)throw new IllegalStateException("HTTP "+conn.getResponseCode());
            ByteArrayOutputStream memory=new ByteArrayOutputStream();
            try(InputStream input=conn.getInputStream()){
                byte[] data=new byte[8192];int size,total=0;
                while((size=input.read(data))!=-1){
                    total+=size;
                    if(total>maxBytes)throw new IllegalStateException("Response too large");
                    memory.write(data,0,size);
                }
            }
            return memory.toString(StandardCharsets.UTF_8);
        }finally{conn.disconnect();}
    }
    static int compare(String v1,String v2){
        String[] a=v1.split("\\."),b=v2.split("\\.");
        for(int i=0;i<Math.max(a.length,b.length);i++){
            int x=i<a.length?Integer.parseInt(a[i]):0;
            int y=i<b.length?Integer.parseInt(b[i]):0;
            if(x!=y)return Integer.compare(x,y);
        }
        return 0;
    }
    public static Release check() throws Exception{
        JSONArray releases=new JSONArray(read(RELEASE_API,750_000));
        Release best=null;
        for(int i=0;i<releases.length();i++){
            JSONObject release=releases.getJSONObject(i);
            String tag=release.optString("tag_name","");
            if(!tag.matches("android-v[0-9]+\\.[0-9]+\\.[0-9]+")
                ||release.optBoolean("draft",true)
                ||release.optBoolean("prerelease",false))continue;
            String version=tag.substring("android-v".length());
            if(compare(version,BuildConfig.VERSION_NAME)<=0)continue;
            JSONArray assets=release.optJSONArray("assets");
            if(assets==null)continue;
            String apk="ProstoKVN-Android-v"+version+"-arm64.apk";
            String sha=apk+".sha256";
            String apkUrl=null,shaUrl=null,digest=null;
            for(int j=0;j<assets.length();j++){
                JSONObject a=assets.getJSONObject(j);
                if(apk.equals(a.optString("name"))){
                    apkUrl=a.optString("browser_download_url");
                    digest=a.optString("digest","");
                }
                if(sha.equals(a.optString("name")))
                    shaUrl=a.optString("browser_download_url");
            }
            if(apkUrl==null||shaUrl==null)continue;
            if(best==null||compare(version,best.version)>0){
                best=new Release();
                best.version=version;best.tag=tag;best.apkUrl=apkUrl;
                best.shaUrl=shaUrl;best.digest=digest;
            }
        }
        return best;
    }
    private static String sha256(File file)throws Exception{
        MessageDigest hasher=MessageDigest.getInstance("SHA-256");
        try(InputStream input=new java.io.FileInputStream(file)){
            byte[] buffer=new byte[32_768];int read;
            while((read=input.read(buffer))!=-1)hasher.update(buffer,0,read);
        }
        StringBuilder out=new StringBuilder();
        for(byte c:hasher.digest())out.append(String.format(Locale.ROOT,"%02x",c&0xff));
        return out.toString();
    }
    public static File download(Context context,Release release)throws Exception{
        if(release==null||!release.tag.matches("android-v[0-9]+\\.[0-9]+\\.[0-9]+"))
            throw new IllegalArgumentException("Invalid Android release");
        String canonical="https://github.com/GRESHNIK2019/ProstoKVN/releases/download/"
            +release.tag+"/ProstoKVN-Android-v"+release.version+"-arm64.apk";
        if(!canonical.equals(release.apkUrl))
            throw new SecurityException("Unexpected release URL");
        String shaText=read(release.shaUrl,3000);
        String expected=shaText.trim().split("\\s+")[0].toLowerCase(Locale.ROOT);
        if(!expected.matches("[0-9a-f]{64}"))throw new SecurityException("Invalid checksum");
        if(release.digest!=null&&!release.digest.isBlank()
            &&!release.digest.equalsIgnoreCase("sha256:"+expected))
            throw new SecurityException("Digest mismatch");
        File tmp=new File(context.getCacheDir(),"update.apk.tmp");
        File dest=new File(context.getCacheDir(),"update.apk");
        if(tmp.exists())tmp.delete();
        HttpURLConnection conn=(HttpURLConnection)new URL(release.apkUrl).openConnection();
        conn.setConnectTimeout(18000);conn.setReadTimeout(45_000);
        conn.setRequestProperty("User-Agent","ProstoKVN-Android");
        try{
            if(conn.getResponseCode()!=200)throw new IllegalStateException("APK HTTP "+conn.getResponseCode());
            long total=0;
            try(InputStream input=conn.getInputStream();FileOutputStream output=new FileOutputStream(tmp)){
                byte[] data=new byte[65_536];int n;
                while((n=input.read(data))!=-1){
                    total+=n;
                    if(total>180_000_000)throw new IllegalArgumentException("APK too large");
                    output.write(data,0,n);
                }
                output.getFD().sync();
            }
            if(total<100_000||!expected.equals(sha256(tmp)))
                throw new SecurityException("APK SHA-256 verification failed");
            if(dest.exists()&&!dest.delete())throw new IllegalStateException("Cannot replace old APK");
            if(!tmp.renameTo(dest))throw new IllegalStateException("Cannot move APK");
            return dest;
        }finally{
            conn.disconnect();
            if(tmp.exists())tmp.delete();
        }
    }
    public static void install(Context context,File apk){
        if(!apk.equals(new File(context.getCacheDir(),"update.apk")))
            throw new SecurityException("Unexpected package location");
        if(Build.VERSION.SDK_INT>=26 && !context.getPackageManager().canRequestPackageInstalls()){
            Intent settings=new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                Uri.parse("package:"+context.getPackageName()));
            settings.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            context.startActivity(settings);
            throw new IllegalStateException("Разреши установку APK из ProstoKVN и повтори установку");
        }
        Intent intent=new Intent(Intent.ACTION_VIEW,
            Uri.parse("content://online.prostokvn.android.updates/update.apk"));
        intent.setDataAndType(intent.getData(),"application/vnd.android.package-archive");
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_GRANT_READ_URI_PERMISSION);
        context.startActivity(intent);
    }
}
