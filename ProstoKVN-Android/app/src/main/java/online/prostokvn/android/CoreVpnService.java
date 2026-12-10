package online.prostokvn.android;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.net.ConnectivityManager;
import android.net.LinkProperties;
import android.net.Network;
import android.net.VpnService;
import android.os.Build;
import android.os.ParcelFileDescriptor;
import android.util.Log;
import io.nekohasekai.libbox.*;
import java.io.File;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Enumeration;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class CoreVpnService extends VpnService {
    public static final String START="online.prostokvn.android.CONNECT";
    public static final String STOP="online.prostokvn.android.DISCONNECT";
    public static final String STATE="online.prostokvn.android.VPN_STATE";
    private static final String CHANNEL="prostokvn_vpn";
    private static final int NOTIFICATION_ID=14;
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private CommandServer server;
    private InterfaceUpdateListener listener;
    private boolean initialized=false;
    private volatile boolean running=false;
    private int tunFd=-1;
    private static volatile boolean active=false;
    public static boolean isActive(){return active;}
    private void report(String status) {
        Intent change=new Intent(STATE).setPackage(getPackageName());
        change.putExtra("status",status).putExtra("active",active);
        sendBroadcast(change);
    }
    @Override public int onStartCommand(Intent intent,int flags,int startId) {
        if(intent!=null&&STOP.equals(intent.getAction())){
            worker.execute(() -> { teardown();stopForeground(STOP_FOREGROUND_REMOVE);stopSelf(); });
            return START_NOT_STICKY;
        }
        showNotification("Подключение...");
        String json=intent==null?null:intent.getStringExtra("config");
        if(json==null||json.length()>128_000){
            report("Нет выбранной конфигурации");
            stopSelf();return START_NOT_STICKY;
        }
        worker.execute(() -> {
            try {
                initialize();
                Libbox.checkConfig(json);
                server=new CommandServer(new Events(),new Platform());
                server.start();
                server.startOrReloadService(json,new OverrideOptions());
                running=true;active=true;
                showNotification("VPN подключён");
                report("Туннель запущен • VPN-выход требует проверки");
            }catch(Throwable error){
                // Credentials and connection details must never appear in logs.
                Log.e("ProstoKVN","Core start error: "+error.getClass().getSimpleName());
                report("Ошибка запуска VPN: "+error.getClass().getSimpleName());
                teardown();stopSelf();
            }
        });
        return START_NOT_STICKY;
    }
    private void initialize() throws Exception {
        if(initialized)return;
        File files=getFilesDir();File tmp=getCacheDir();
        SetupOptions options=new SetupOptions();
        options.setBasePath(files.getAbsolutePath());
        options.setWorkingPath(files.getAbsolutePath());
        options.setTempPath(tmp.getAbsolutePath());
        options.setFixAndroidStack(true);
        options.setAppVersion(BuildConfig.VERSION_NAME);
        options.setAppMarketingVersion(BuildConfig.VERSION_NAME);
        Libbox.setup(options);
        initialized=true;
    }
    private void showNotification(String content){
        NotificationManager manager=(NotificationManager)getSystemService(NOTIFICATION_SERVICE);
        if(Build.VERSION.SDK_INT>=26)
            manager.createNotificationChannel(new NotificationChannel(CHANNEL,
                "ProstoKVN VPN",NotificationManager.IMPORTANCE_LOW));
        PendingIntent app=PendingIntent.getActivity(this,0,
            new Intent(this,MainActivity.class),
            PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT);
        PendingIntent stop=PendingIntent.getService(this,1,
            new Intent(this,CoreVpnService.class).setAction(STOP),
            PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT);
        Notification notification=new Notification.Builder(this,CHANNEL)
            .setSmallIcon(android.R.drawable.ic_lock_lock)
            .setContentTitle("ProstoKVN")
            .setContentText(content).setContentIntent(app)
            .setOngoing(true)
            .addAction(android.R.drawable.ic_menu_close_clear_cancel,"Отключить",stop)
            .build();
        startForeground(NOTIFICATION_ID,notification);
    }
    private synchronized void teardown(){
        active=false;running=false;
        try{if(server!=null)server.closeService();}catch(Throwable ignored){}
        try{if(server!=null)server.close();}catch(Throwable ignored){}
        server=null;
        if(tunFd>=0){
            try{ParcelFileDescriptor.adoptFd(tunFd).close();}catch(Throwable ignored){}
            tunFd=-1;
        }
        report("Отключено");
    }
    @Override public void onRevoke(){worker.execute(this::teardown);super.onRevoke();}
    @Override public void onDestroy(){
        teardown();worker.shutdownNow();super.onDestroy();
    }

    private final class Events implements CommandServerHandler {
        @Override public int connectSSHAgent(){return -1;}
        @Override public SystemProxyStatus getSystemProxyStatus() {
            SystemProxyStatus status=new SystemProxyStatus();status.setAvailable(false);return status;
        }
        @Override public void serviceReload(){}
        @Override public void serviceStop(){worker.execute(CoreVpnService.this::teardown);}
        @Override public void setSystemProxyEnabled(boolean enabled){}
        @Override public void triggerNativeCrash(){}
        @Override public void writeDebugMessage(String message){
            // Sensitive proxy configs and subscription credentials are never logged.
        }
    }

    private final class Platform implements PlatformInterface {
        @Override public int openTun(TunOptions options)throws Exception {
            // sing-box owns packet processing; VpnService only grants the TUN FD.
            Builder builder=new Builder().setSession("ProstoKVN")
                .setMtu(Math.max(1280,Math.min(options.getMTU(),1500)));
            builder.addAddress("172.19.0.1",30);
            builder.addAddress("fdfe:dcba:9876::1",126);
            builder.addDnsServer("1.1.1.1");
            builder.addRoute("0.0.0.0",0);
            builder.addRoute("::",0);
            // Android enforces these exclusions at the OS level: excluded apps
            // never enter this VPN's TUN, regardless of imported routing rules.
            java.util.LinkedHashSet<String> bypass=new java.util.LinkedHashSet<>();
            bypass.add(getPackageName()); // Subscription/update downloads remain direct.
            org.json.JSONArray saved=new SecureData(CoreVpnService.this)
                .load().optJSONArray("excludedApps");
            if(saved!=null)for(int i=0;i<saved.length()&&i<500;i++){
                String name=saved.optString(i,"");
                if(name.matches("[a-zA-Z][a-zA-Z0-9_]*(\\.[a-zA-Z0-9_]+)+"))
                    bypass.add(name);
            }
            int applied=0;
            for(String packageName:bypass){
                try {
                    builder.addDisallowedApplication(packageName);
                    applied++;
                } catch(android.content.pm.PackageManager.NameNotFoundException ignored) {
                    // The app was uninstalled after it was excluded.
                }
            }
            Log.i("ProstoKVN","App bypass exclusions applied: "+applied);
            builder.setBlocking(false);
            ParcelFileDescriptor pfd=builder.establish();
            if(pfd==null)throw new Exception("Android не разрешил VPN");
            tunFd=pfd.detachFd();
            return tunFd;
        }
        @Override public void autoDetectInterfaceControl(int fd)throws Exception {
            if(!protect(fd))throw new Exception("Не удалось исключить VPN-сокет из TUN");
        }
        @Override public boolean usePlatformAutoDetectInterfaceControl(){return true;}
        @Override public void startDefaultInterfaceMonitor(InterfaceUpdateListener value) {
            listener=value;notifyNetwork();
        }
        private void notifyNetwork() {
            InterfaceUpdateListener l=listener;if(l==null)return;
            try {
                ConnectivityManager mgr=(ConnectivityManager)getSystemService(CONNECTIVITY_SERVICE);
                Network network=mgr.getActiveNetwork();
                LinkProperties links=mgr.getLinkProperties(network);
                String name=links==null?"":links.getInterfaceName();
                java.net.NetworkInterface iface=name.isEmpty()?null:java.net.NetworkInterface.getByName(name);
                if(iface!=null)l.updateDefaultInterface(name,iface.getIndex(),false,false);
            }catch(Exception ignored){}
        }
        @Override public void closeDefaultInterfaceMonitor(InterfaceUpdateListener value){
            if(listener==value)listener=null;
        }
        @Override public NetworkInterfaceIterator getInterfaces(){
            List<io.nekohasekai.libbox.NetworkInterface> all=new ArrayList<>();
            try{
                Enumeration<java.net.NetworkInterface> interfaces=java.net.NetworkInterface.getNetworkInterfaces();
                while(interfaces.hasMoreElements()){
                    java.net.NetworkInterface iface=interfaces.nextElement();
                    if(!iface.isUp()||iface.getName().startsWith("tun"))continue;
                    io.nekohasekai.libbox.NetworkInterface item=new io.nekohasekai.libbox.NetworkInterface();
                    item.setName(iface.getName());
                    item.setIndex(iface.getIndex());
                    item.setMTU(iface.getMTU());
                    item.setFlags(1);
                    item.setType(iface.getName().startsWith("wlan")?Libbox.InterfaceTypeWIFI:
                        iface.getName().startsWith("rmnet")?Libbox.InterfaceTypeCellular:Libbox.InterfaceTypeOther);
                    all.add(item);
                }
            }catch(Exception ignored){}
            return new NetworkInterfaceIterator(){
                int cursor=0;
                @Override public boolean hasNext(){return cursor<all.size();}
                @Override public io.nekohasekai.libbox.NetworkInterface next(){return all.get(cursor++);}
            };
        }
        @Override public boolean includeAllNetworks(){return false;}
        @Override public LocalDNSTransport localDNSTransport(){return null;}
        @Override public boolean underNetworkExtension(){return false;}
        @Override public boolean usePlatformBridge(){return false;}
        @Override public boolean usePlatformShell(){return false;}
        @Override public boolean useProcFS(){return false;}
        @Override public void cancelNotification(String title,int id){}
        @Override public void sendNotification(io.nekohasekai.libbox.Notification notification){}
        @Override public void checkPlatformShell()throws Exception{throw new UnsupportedOperationException();}
        @Override public void clearDNSCache(){}
        @Override public void closeNeighborMonitor(NeighborUpdateListener update){}
        @Override public void startNeighborMonitor(NeighborUpdateListener update){}
        @Override public BridgeSession createBridge(BridgeOptions options)throws Exception{
            throw new UnsupportedOperationException("Platform bridge unavailable");
        }
        @Override public ConnectionOwner findConnectionOwner(int protocol,String src,int srcPort,String dst,int dstPort)throws Exception{
            throw new UnsupportedOperationException("Connection owner lookup unavailable");
        }
        @Override public String lookupSFTPServer()throws Exception{throw new UnsupportedOperationException();}
        @Override public PlatformUser lookupUser(String name)throws Exception{throw new UnsupportedOperationException();}
        @Override public ShellSession openShellSession(PlatformUser user,String cmd,StringIterator args,
            String cwd,int rows,int cols)throws Exception{throw new UnsupportedOperationException();}
        @Override public String readSystemSSHHostKey()throws Exception{throw new UnsupportedOperationException();}
        @Override public WIFIState readWIFIState(){return new WIFIState("","");}
        @Override public void registerMyInterface(String name){}
        @Override public String tailscaleHostname(){return "";}
    }
}
