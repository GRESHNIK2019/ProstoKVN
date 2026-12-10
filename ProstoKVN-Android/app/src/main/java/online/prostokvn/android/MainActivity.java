package online.prostokvn.android;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.VpnService;
import android.os.Build;
import android.os.Bundle;
import android.text.InputType;
import android.text.TextUtils;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.InputMethodManager;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Spinner;
import android.widget.TextView;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.File;
import java.text.DateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Native mobile interface, built for portrait phones and accessible touch targets. */
public final class MainActivity extends Activity {
    private static final int REQUEST_VPN=332;
    private static final String[] TABS={"VPN","Подписки","Ещё"};
    private static final String[] FORMATS={"Автоматически","Base64 / V2Ray","Mihomo YAML","sing-box JSON","Xray JSON"};
    private static final String[] FORMAT_IDS={"auto","base64","mihomo","singbox","xray"};
    private final ExecutorService tasks=Executors.newSingleThreadExecutor();
    private final ArrayList<Subscriptions.Profile> profiles=new ArrayList<>();
    private final ArrayList<Node> nodes=new ArrayList<>();
    private final ArrayList<String> directDomains=new ArrayList<>();
    private final java.util.HashSet<String> excludedApps=new java.util.HashSet<>();
    private final ArrayList<String> history=new ArrayList<>();
    private SecureData store;
    private int tab=0, selectedNode=0, chosenProfile=-1;
    private boolean dark=true, busy=false, receiverRegistered=false;
    private boolean editProfile=false, advancedFormat=false, showApps=false,
        showDomains=false, showUpdates=false, showJournal=false;
    private String importDraft="", importInfo="";
    private TextView importMessage;
    private int bg,card,header,fg,muted,mint,stroke,danger,selection;
    private LinearLayout base,screen,bar;
    private TextView vpnStatus,summaryText,logText;
    private EditText nameEditor,urlEditor,domainEditor;
    private Spinner formatSpinner,nodeSpinner;
    private String status="Не подключено";
    private AndroidUpdates.Release availableUpdate;
    private File downloadedUpdate;

    private final BroadcastReceiver vpnReceiver=new BroadcastReceiver(){
        @Override public void onReceive(Context context,Intent intent){
            if(CoreVpnService.STATE.equals(intent.getAction())){
                status=intent.getStringExtra("status");
                if(status==null)status="Статус не получен";
                log("Состояние VPN: "+(intent.getBooleanExtra("active",false)?"подключён":"не подключён"));
                if(tab==0)render();
            }
        }
    };
    private void palette(){
        bg=Color.parseColor(dark?"#0B191C":"#F0F7F4");
        card=Color.parseColor(dark?"#162E32":"#FFFFFF");
        header=Color.parseColor(dark?"#182D31":"#E4F0EB");
        fg=Color.parseColor(dark?"#F3FFFB":"#183D3C");
        muted=Color.parseColor(dark?"#A2C7C5":"#557871");
        mint=Color.parseColor(dark?"#A2E7CB":"#2E8D74");
        stroke=Color.parseColor(dark?"#305154":"#CFDFD8");
        danger=Color.parseColor("#E0A94A");
        selection=Color.parseColor(dark?"#20584D":"#D4F1E6");
        getWindow().setStatusBarColor(header);
        getWindow().setNavigationBarColor(bg);
        getWindow().getDecorView().setSystemUiVisibility(dark?0:View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR);
    }
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        store=new SecureData(this);
        restore();
        palette();
        if(BuildConfig.DEBUG && "online.prostokvn.android.TEST_UI_SUBSCRIPTIONS"
            .equals(getIntent().getAction()))tab=1;
        if(BuildConfig.DEBUG && "online.prostokvn.android.TEST_UI_MORE"
            .equals(getIntent().getAction()))tab=2;
        render();
        if(BuildConfig.DEBUG
            && "online.prostokvn.android.TEST_IMPORT".equals(getIntent().getAction())) {
            try { ImportSelfTest.run(); }
            catch(Exception testError) {
                android.util.Log.e("ProstoKVNTest",
                    "IMPORT_FIXTURE_FAILED: "+testError.getClass().getSimpleName());
            }
        }
        if(BuildConfig.DEBUG
            && "online.prostokvn.android.TEST_LIVE_IMPORT".equals(getIntent().getAction())) {
            tasks.execute(()->{
                java.io.File input=new java.io.File(getFilesDir(),"import-diagnostic.tmp");
                try {
                    if(!input.isFile())throw new IllegalStateException("No test input");
                    String raw=new String(java.nio.file.Files.readAllBytes(input.toPath()),
                        java.nio.charset.StandardCharsets.UTF_8).trim();
                    input.delete();
                    // Probe only the root URL (no token/path) and a control
                    // endpoint. Never print subscription URLs or credentials.
                    String probeBase=new java.net.URL(new java.net.URL(raw).getProtocol(),
                        new java.net.URL(raw).getHost(),new java.net.URL(raw).getPort(),"/").toString();
                    String[] probes={probeBase,"https://api.github.com/"};
                    for(int pi=0;pi<probes.length;pi++){
                        String target=pi==0?"SUBSCRIPTION_HOST":"GITHUB_CONTROL";
                        try{
                            java.net.HttpURLConnection response=(java.net.HttpURLConnection)
                                new java.net.URL(probes[pi]).openConnection();
                            response.setConnectTimeout(6500);
                            response.setReadTimeout(6500);
                            try{
                                android.util.Log.i("ProstoKVNNetTest",
                                    target+" HTTP="+response.getResponseCode());
                            }finally{response.disconnect();}
                        }catch(Throwable netError){
                            android.util.Log.e("ProstoKVNNetTest",
                                target+" FAILED="+netError.getClass().getSimpleName());
                        }
                    }
                    Subscriptions.Result result=Subscriptions.load(raw,"auto","Test");
                    android.util.Log.i("ProstoKVNLiveTest",
                        "REAL_SUBSCRIPTION_IMPORT_PASS count="+result.nodes.size()
                        +" format="+result.format);
                }catch(Throwable error){
                    android.util.Log.e("ProstoKVNLiveTest",
                        "REAL_SUBSCRIPTION_IMPORT_FAILED class="+error.getClass().getSimpleName()
                        +" reason="+(error instanceof java.net.UnknownHostException?"DNS":
                        error instanceof javax.net.ssl.SSLException?"TLS":
                        error instanceof java.net.SocketTimeoutException?"TIMEOUT":
                        error instanceof java.io.IOException?"NETWORK_OR_HTTP":"PARSER"));
                }finally{if(input.exists())input.delete();}
            });
        }
        if(BuildConfig.DEBUG
            && "online.prostokvn.android.TEST_PROTOCOLS".equals(getIntent().getAction())) {
            try { ProtocolSelfTest.run(this); }
            catch(Throwable testError) {
                android.util.Log.e("ProstoKVNProtocol",
                    "PROTOCOL_FIXTURE_FAILED: "+testError.getClass().getSimpleName()
                    +": "+(testError.getMessage()==null?"unknown":
                        testError.getMessage().replaceAll("(?i)(password|uuid|auth|secret)=[^, ]+","[redacted]")));
            }
        }
    }
    @Override protected void onResume(){
        super.onResume();
        if(!receiverRegistered){
            IntentFilter filter=new IntentFilter(CoreVpnService.STATE);
            if(Build.VERSION.SDK_INT>=33)
                registerReceiver(vpnReceiver,filter,Context.RECEIVER_NOT_EXPORTED);
            else registerReceiver(vpnReceiver,filter);
            receiverRegistered=true;
        }
        if(CoreVpnService.isActive())status="Туннель запущен • проверь VPN-выход";
        if(tab==0&&screen!=null)render();
    }
    @Override protected void onPause(){
        if(receiverRegistered){unregisterReceiver(vpnReceiver);receiverRegistered=false;}
        super.onPause();
    }
    @Override protected void onDestroy(){tasks.shutdownNow();super.onDestroy();}
    private int dp(float d){return (int)(getResources().getDisplayMetrics().density*d+0.5f);}
    private GradientDrawable shape(int color,int radius,int outline){
        GradientDrawable drawable=new GradientDrawable();
        drawable.setColor(color);drawable.setCornerRadius(dp(radius));
        if(outline!=0)drawable.setStroke(dp(1),outline);
        return drawable;
    }
    private LinearLayout col(){
        LinearLayout box=new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        return box;
    }
    private LinearLayout row(){
        LinearLayout box=new LinearLayout(this);
        box.setOrientation(LinearLayout.HORIZONTAL);
        box.setGravity(Gravity.CENTER_VERTICAL);
        return box;
    }
    private TextView text(String str,float size,boolean bold,int color){
        TextView view=new TextView(this);
        view.setText(str);view.setTextSize(size);view.setTextColor(color);
        if(bold)view.setTypeface(Typeface.DEFAULT,Typeface.BOLD);
        view.setGravity(Gravity.CENTER_VERTICAL);
        view.setIncludeFontPadding(true);
        return view;
    }
    private void pad(View view,int h,int v){view.setPadding(dp(h),dp(v),dp(h),dp(v));}
    private LinearLayout card(){
        LinearLayout v=col();pad(v,15,15);
        v.setBackground(shape(card,14,stroke));
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);
        lp.bottomMargin=dp(12);screen.addView(v,lp);return v;
    }
    private Button button(String title,boolean primary,Runnable action){
        Button b=new Button(this);
        b.setText(title);b.setAllCaps(false);b.setTextSize(12);
        b.setMinHeight(dp(48));b.setTextColor(primary?(dark?Color.BLACK:Color.WHITE):fg);
        b.setBackground(shape(primary?mint:header,11,primary?0:stroke));
        b.setOnClickListener(v -> action.run());
        return b;
    }
    private EditText input(String hint,String value){
        EditText e=new EditText(this);
        e.setSingleLine(true);e.setTextSize(13);e.setTextColor(fg);
        e.setHintTextColor(muted);e.setHint(hint);e.setText(value);
        e.setSelection(e.length());e.setBackground(shape(bg,9,stroke));
        pad(e,12,10);e.setMinHeight(dp(47));
        return e;
    }
    private void caption(LinearLayout where,String title){
        TextView t=text(title,11,false,muted);
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);
        lp.topMargin=dp(12);lp.bottomMargin=dp(6);where.addView(t,lp);
    }
    private void add(LinearLayout p,View child,int top){
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);
        lp.topMargin=dp(top);p.addView(child,lp);
    }
    private void rowButtons(LinearLayout container,Button left,Button right){
        LinearLayout line=row();line.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout.LayoutParams a=new LinearLayout.LayoutParams(0,dp(48),1);
        a.rightMargin=dp(8);line.addView(left,a);
        line.addView(right,new LinearLayout.LayoutParams(0,dp(48),1));
        add(container,line,12);
    }
    private Spinner spinner(List<String> items,int selected){
        Spinner spinner=new Spinner(this);
        ArrayAdapter<String> adapter=new ArrayAdapter<>(this,
            android.R.layout.simple_spinner_dropdown_item,items);
        spinner.setAdapter(adapter);
        spinner.setSelection(Math.max(0,Math.min(selected,items.size()-1)));
        spinner.setMinimumHeight(dp(48));
        spinner.setBackground(shape(header,9,stroke));
        spinner.setPadding(dp(10),0,dp(4),0);
        return spinner;
    }
    private void render(){
        palette();
        base=col();
        base.setBackgroundColor(bg);
        setContentView(base);
        LinearLayout top=row();
        pad(top,16,9);
        top.setBackgroundColor(header);
        TextView power=text("●",24,true,mint);
        top.addView(power,new LinearLayout.LayoutParams(dp(32),dp(39)));
        LinearLayout brand=col();
        brand.addView(text("ProstoKVN",21,true,fg));
        brand.addView(text("VPN для Android",10,false,muted));
        top.addView(brand,new LinearLayout.LayoutParams(0,-2,1));
        top.addView(text("v"+BuildConfig.VERSION_NAME,11,false,muted));
        base.addView(top);

        ScrollView scrolling=new ScrollView(this);
        scrolling.setFillViewport(true);
        scrolling.setVerticalScrollBarEnabled(false);
        screen=col();
        pad(screen,14,17);
        scrolling.addView(screen);
        base.addView(scrolling,new LinearLayout.LayoutParams(-1,0,1));
        switch(tab){
            case 0: overview();break;
            case 1: settings();break;
            default: more();break;
        }

        LinearLayout bottom=row();
        pad(bottom,10,8);
        bottom.setBackgroundColor(header);
        for(int i=0;i<TABS.length;i++){
            final int index=i;
            TextView label=text(TABS[i],13,true,
                i==tab?(dark?Color.BLACK:Color.WHITE):fg);
            label.setGravity(Gravity.CENTER);
            label.setMinHeight(dp(51));
            label.setBackground(shape(i==tab?mint:card,11,i==tab?0:stroke));
            label.setContentDescription("Открыть "+TABS[i]);
            label.setOnClickListener(v->{tab=index;render();});
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,dp(51),1);
            lp.rightMargin=dp(5);
            bottom.addView(label,lp);
        }
        base.addView(bottom,new LinearLayout.LayoutParams(-1,-2));
    }

    private void overview(){
        LinearLayout hero=card();
        add(hero,text("ВАШ VPN",12,true,muted),0);
        add(hero,text(CoreVpnService.isActive()?"Подключено":"Не подключено",
            26,true,CoreVpnService.isActive()?mint:fg),14);
        vpnStatus=text(status,12,false,CoreVpnService.isActive()?mint:muted);
        add(hero,vpnStatus,5);
        Button power=button(CoreVpnService.isActive()?"Отключить VPN":"Подключить VPN",
            !CoreVpnService.isActive(),CoreVpnService.isActive()?this::disconnect:this::connect);
        power.setTextSize(16);
        power.setMinHeight(dp(62));
        add(hero,power,20);

        LinearLayout selectionCard=card();
        add(selectionCard,text("Сервер",17,true,fg),0);
        ArrayList<String> options=new ArrayList<>();
        for(Node node:nodes)options.add(node.label());
        if(options.isEmpty())options.add("Серверов пока нет");
        nodeSpinner=spinner(options,selectedNode);
        add(selectionCard,nodeSpinner,12);
        add(selectionCard,text(nodes.isEmpty()
            ?"Добавь ссылку подписки, чтобы появились серверы."
            :nodes.size()+" серверов из "+profiles.size()+" подписок",
            12,false,muted),11);
        if(nodes.isEmpty()){
            add(selectionCard,button("+ Добавить подписку",true,()->{tab=1;render();}),14);
        } else {
            rowButtons(selectionCard,
                button("Обновить",false,()->refreshAll(false)),
                button("Проверить IP",false,this::checkEgress));
        }
        add(screen,text("Настройки и исключения находятся в разделе «Ещё».",
            11,false,muted),7);
    }

    private void settings(){
        add(screen,text("Подписки",22,true,fg),0);
        add(screen,text("Вставь ссылку — серверы появятся автоматически.",
            12,false,muted),5);

        LinearLayout subscriptions=card();
        add(subscriptions,text("Источники  ·  "+profiles.size(),16,true,fg),0);
        for(int i=0;i<profiles.size();i++){
            final int chosen=i;
            Subscriptions.Profile source=profiles.get(i);
            LinearLayout line=row();
            pad(line,10,7);
            line.setMinimumHeight(dp(56));
            line.setBackground(shape(chosenProfile==i&&editProfile?selection:header,
                10,chosenProfile==i&&editProfile?mint:stroke));
            LinearLayout labels=col();
            add(labels,text(source.name,13,true,fg),0);
            add(labels,text(source.nodes.size()+" серверов · "+source.detected,
                10,false,muted),3);
            line.addView(labels,new LinearLayout.LayoutParams(0,-2,1));
            line.addView(text("⋯",21,true,mint),
                new LinearLayout.LayoutParams(dp(30),-2));
            line.setOnClickListener(v->{
                chosenProfile=chosen;
                editProfile=true;
                advancedFormat=false;
                importDraft="";
                importInfo="";
                render();
            });
            add(subscriptions,line,9);
        }
        if(profiles.isEmpty())
            add(subscriptions,text("Подписок пока нет",12,false,muted),8);
        rowButtons(subscriptions,
            button("+ Новая",false,()->{
                chosenProfile=-1;editProfile=false;advancedFormat=false;
                importDraft="";importInfo="";render();
            }),
            button("Обновить все",false,()->refreshAll(false)));

        Subscriptions.Profile current=editProfile&&chosenProfile>=0
            &&chosenProfile<profiles.size()?profiles.get(chosenProfile):null;
        LinearLayout importer=card();
        add(importer,text(current==null?"Добавить подписку":"Изменить подписку",
            17,true,fg),0);
        add(importer,text("Поддерживаются HTTPS, VLESS, Hysteria, Base64, YAML и JSON.",
            11,false,muted),5);
        if(current!=null){
            caption(importer,"Название");
            nameEditor=input("Название",current.name);
            add(importer,nameEditor,0);
        }else{
            nameEditor=input("Название","Подписка "+(profiles.size()+1));
        }
        caption(importer,current!=null?"Ссылка или конфигурация":"Ссылка на подписку");
        urlEditor=input("https://… или ссылка VLESS / Hysteria",
            !importDraft.isEmpty()?importDraft:current==null?"":current.url);
        urlEditor.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI);
        urlEditor.addTextChangedListener(new android.text.TextWatcher(){
            @Override public void beforeTextChanged(CharSequence text,int start,int count,int after){}
            @Override public void onTextChanged(CharSequence text,int start,int before,int count){
                importDraft=text.toString();
            }
            @Override public void afterTextChanged(android.text.Editable editable){}
        });
        add(importer,urlEditor,0);

        String selectedFormat=current==null?"auto":current.format;
        formatSpinner=spinner(java.util.Arrays.asList(FORMATS),indexOfFormat(selectedFormat));
        if(advancedFormat){
            caption(importer,"Формат");
            add(importer,formatSpinner,0);
        }else {
            add(importer,text("Формат определяется автоматически",11,false,muted),9);
        }
        add(importer,button(advancedFormat?"Скрыть выбор формата":"Другой формат ▾",
            false,()->{advancedFormat=!advancedFormat;render();}),7);
        importMessage=text(importInfo,12,false,danger);
        add(importer,importMessage,9);
        importMessage.setVisibility(importInfo.isEmpty()?View.GONE:View.VISIBLE);
        add(importer,button(busy?"Загрузка серверов…":
            current==null?"Добавить серверы":"Сохранить изменения",
            true,this::importProfile),12);
        if(current!=null)
            add(importer,button("Удалить эту подписку",false,()->{
                new AlertDialog.Builder(this)
                    .setTitle("Удалить подписку?")
                    .setMessage(current.name+" — серверы этого источника исчезнут из списка.")
                    .setNegativeButton("Отмена",null)
                    .setPositiveButton("Удалить",(dlg,which)->{
                        profiles.remove(current);chosenProfile=-1;
                        editProfile=false;importDraft="";importInfo="";
                        rebuildNodes();persist();render();
                    }).show();
            }),8);

        add(screen,text("Настройки и исключения доступны во вкладке «Ещё».",
            11,false,muted),7);
    }

    private void expandable(String title,String summary,boolean open,Runnable onClick){
        LinearLayout header=card();
        LinearLayout line=row();
        TextView label=text(title,15,true,fg);
        line.addView(label,new LinearLayout.LayoutParams(0,dp(32),1));
        line.addView(text(open?"⌃":"⌄",22,true,mint));
        header.addView(line);
        if(summary!=null&&!summary.isEmpty())
            add(header,text(summary,11,false,muted),4);
        header.setOnClickListener(v->onClick.run());
    }

    private void more(){
        add(screen,text("Ещё",22,true,fg),0);
        add(screen,text("Дополнительные настройки без лишних меню.",12,false,muted),5);
        expandable("Приложения без VPN",
            excludedApps.size()+" исключено",showApps,
            ()->{showApps=!showApps;render();});
        if(showApps) bypassApps();
        expandable("Сайты напрямую",
            directDomains.size()+" правил",showDomains,
            ()->{showDomains=!showDomains;render();});
        if(showDomains) bypassDomains();
        expandable("Обновление Android",BuildConfig.VERSION_NAME,
            showUpdates,()->{showUpdates=!showUpdates;render();});
        if(showUpdates){
            LinearLayout updates=card();
            add(updates,text("GitHub Releases · APK с проверкой SHA-256",
                12,false,muted),0);
            add(updates,button("Проверить обновление",true,this::checkUpdates),11);
            if(downloadedUpdate!=null&&downloadedUpdate.isFile())
                add(updates,button("Установить проверенный APK",false,()->{
                    try{AndroidUpdates.install(this,downloadedUpdate);}
                    catch(Exception e){toast(e.getMessage());}
                }),9);
        }
        LinearLayout theme=card();
        add(theme,text("Оформление",15,true,fg),0);
        add(theme,button(dark?"Светлая тема":"Тёмная тема",
            false,()->{dark=!dark;persist();render();}),8);

        expandable("Журнал",history.size()+" событий",
            showJournal,()->{showJournal=!showJournal;render();});
        if(showJournal) journal();
    }

    private void bypassApps(){
        LinearLayout apps=card();
        add(apps,text("Какие приложения пойдут без VPN?",14,true,fg),0);
        add(apps,text("Выбор сохраняется, изменения применятся после переподключения.",
            12,false,muted),6);
        add(apps,button("Выбрать приложения",true,
            ()->BypassAppPicker.show(this,excludedApps,selected->{
                excludedApps.clear();excludedApps.addAll(selected);
                persist();log("Изменён обход VPN для приложений");render();
                toast(CoreVpnService.isActive()
                    ?"Применится после переподключения"
                    :"Исключения сохранены");
            })),12);
    }

    private void bypassDomains(){
        LinearLayout box=card();
        add(box,text("Сайты напрямую",14,true,fg),0);
        domainEditor=input("example.ru","");
        add(box,domainEditor,11);
        add(box,button("+ Добавить сайт",true,()->{
            String domain=domainEditor.getText().toString().trim().toLowerCase(Locale.ROOT);
            if(!domain.matches("[a-z0-9][a-z0-9.\\-]{0,252}[a-z0-9]")){
                toast("Укажи корректный домен");return;
            }
            if(!directDomains.contains(domain))directDomains.add(domain);
            persist();log("Домен добавлен в обход VPN");render();
            toast("Применится после переподключения");
        }),9);
        for(String domain:new ArrayList<>(directDomains)){
            LinearLayout line=row();
            TextView label=text(domain,12,true,fg);
            line.addView(label,new LinearLayout.LayoutParams(0,dp(42),1));
            line.addView(button("Удалить",false,()->{
                directDomains.remove(domain);persist();render();
                toast("Применится после переподключения");
            }),new LinearLayout.LayoutParams(dp(100),dp(43)));
            add(box,line,7);
        }
    }

    private void journal(){
        LinearLayout logs=card();
        logText=text(history.isEmpty()?"Нет событий":TextUtils.join("\n",history),
            11,false,fg);
        logText.setTypeface(Typeface.MONOSPACE);
        add(logs,logText,0);
        add(logs,button("Очистить журнал",false,()->{history.clear();render();}),15);
    }

    private int indexOfFormat(String id){
        for(int i=0;i<FORMAT_IDS.length;i++)if(FORMAT_IDS[i].equals(id))return i;
        return 0;
    }
    private void log(String safe){
        String timestamp=DateFormat.getTimeInstance(DateFormat.SHORT).format(new Date());
        history.add("["+timestamp+"] "+safe);
        while(history.size()>120)history.remove(0);
    }
    private void toast(String msg){
        android.widget.Toast.makeText(this,msg,android.widget.Toast.LENGTH_LONG).show();
    }
    private void persist(){
        try{
            JSONObject root=new JSONObject().put("dark",dark).put("selectedNode",selectedNode);
            JSONArray sources=new JSONArray(),domains=new JSONArray();
            for(Subscriptions.Profile p:profiles)sources.put(p.toJson());
            for(String name:directDomains)domains.put(name);
            JSONArray excluded=new JSONArray();
            for(String packageName:excludedApps)excluded.put(packageName);
            root.put("profiles",sources).put("directDomains",domains)
                .put("excludedApps",excluded);
            store.save(root);
        }catch(Exception e){log("Не удалось сохранить настройки");toast("Ошибка сохранения профилей");}
    }
    private void restore(){
        try{
            JSONObject root=store.load();dark=root.optBoolean("dark",true);
            selectedNode=root.optInt("selectedNode",0);
            JSONArray saved=root.optJSONArray("profiles");
            if(saved!=null)for(int i=0;i<saved.length()&&i<30;i++)
                profiles.add(Subscriptions.Profile.fromJson(saved.getJSONObject(i)));
            JSONArray direct=root.optJSONArray("directDomains");
            if(direct!=null)for(int i=0;i<direct.length();i++)
                directDomains.add(direct.getString(i));
            JSONArray excluded=root.optJSONArray("excludedApps");
            if(excluded!=null)for(int i=0;i<excluded.length()&&i<500;i++){
                String packageName=excluded.optString(i,"");
                if(packageName.matches("[a-zA-Z][a-zA-Z0-9_]*(\\.[a-zA-Z0-9_]+)+"))
                    excludedApps.add(packageName);
            }
            rebuildNodes();
            log("Профили загружены из защищённого хранилища");
        }catch(Exception e){log("Ошибка чтения профилей");}
    }
    private void rebuildNodes(){
        String previous=nodes.size()>selectedNode?nodes.get(selectedNode).label():"";
        nodes.clear();HashSet<String> keys=new HashSet<>();
        for(Subscriptions.Profile p:profiles)
            for(Node node:p.nodes){
                String key=node.outbound.optString("type")+"|"+node.outbound.optString("server")
                    +"|"+node.outbound.optInt("server_port")+"|"+node.outbound.optString("uuid");
                if(keys.add(key))nodes.add(node);
            }
        selectedNode=0;
        for(int i=0;i<nodes.size();i++)if(nodes.get(i).label().equals(previous)){selectedNode=i;break;}
    }
    private void importProfile(){
        if(busy){toast("Импорт уже выполняется");return;}
        String name=nameEditor.getText().toString().trim();
        String url=urlEditor.getText().toString().trim();
        String format=FORMAT_IDS[formatSpinner.getSelectedItemPosition()];
        try{Subscriptions.validateInput(url);}
        catch(Exception e){
            importInfo="Вставь HTTPS-ссылку или конфигурацию.";
            if(importMessage!=null){
                importMessage.setText(importInfo);
                importMessage.setVisibility(View.VISIBLE);
            }
            toast(importInfo);
            return;
        }
        if(name.isEmpty())name="Подписка "+(profiles.size()+1);
        if(name.length()>80){toast("Слишком длинное название");return;}
        int index=editProfile?chosenProfile:-1;
        if(index<0&&profiles.size()>=30){toast("Лимит: 30 подписок");return;}
        for(int i=0;i<profiles.size();i++)if(i!=index&&profiles.get(i).url.equals(url)){
            toast("Такая подписка уже добавлена");return;
        }
        String finalName=name;
        busy=true;
        importInfo="Загружаю серверы...";
        if(importMessage!=null){
            importMessage.setText(importInfo);
            importMessage.setVisibility(View.VISIBLE);
        }
        tasks.execute(()->{
            try{
                Subscriptions.Result result=Subscriptions.load(url,format,finalName);
                runOnUiThread(()->{
                    Subscriptions.Profile profile=index>=0&&index<profiles.size()?profiles.get(index):
                        new Subscriptions.Profile(finalName,url,format);
                    profile.name=finalName;profile.url=url;profile.format=format;
                    profile.detected=result.format;profile.nodes=result.nodes;
                    if(index<0)profiles.add(profile);
                    chosenProfile=-1;editProfile=false;
                    importDraft="";importInfo="";
                    rebuildNodes();persist();busy=false;
                    log("Подписка обновлена: "+finalName+", серверов: "+result.nodes.size());
                    render();toast("Загружено "+result.nodes.size()+" серверов");
                });
            }catch(Exception ex){
                runOnUiThread(()->{
                    busy=false;
                    String message=ex instanceof org.json.JSONException
                        ? "Неподдерживаемый JSON. Проверь формат подписки."
                        : ex instanceof java.net.SocketTimeoutException
                            ? "Сервер подписки не ответил вовремя."
                        : ex instanceof java.io.IOException
                            ? "Не удалось получить подписку по HTTPS."
                        : "Не удалось импортировать: "+ex.getClass().getSimpleName();
                    importInfo=message;
                    if(importMessage!=null){
                        importMessage.setText(message);
                        importMessage.setVisibility(View.VISIBLE);
                    }
                    toast(message);
                    log("Ошибка импорта: "+ex.getClass().getSimpleName()
                        +" (ссылка и ключи скрыты)");
                    // Keep the editor fields unchanged so the user can retry.
                });
            }
        });
    }
    private void refreshAll(boolean silent){
        if(busy||profiles.isEmpty()){if(!silent)toast("Нет подписок или импорт уже идёт");return;}
        busy=true;
        tasks.execute(()->{
            int total=0,errors=0;
            for(Subscriptions.Profile p:new ArrayList<>(profiles)){
                try{
                    Subscriptions.Result result=Subscriptions.load(p.url,p.format,p.name);
                    p.nodes=result.nodes;p.detected=result.format;total+=p.nodes.size();
                }catch(Exception exception){errors++;}
            }
            int ok=total,failed=errors;
            runOnUiThread(()->{
                busy=false;rebuildNodes();persist();
                log("Подписки обновлены: "+ok+" серверов, ошибок: "+failed);
                render();if(!silent)toast("Серверов: "+ok+" · ошибок: "+failed);
            });
        });
    }
    private void connect(){
        if(nodes.isEmpty()){toast("Сначала добавь подписку");tab=1;render();return;}
        if(nodeSpinner!=null)selectedNode=nodeSpinner.getSelectedItemPosition();
        if(selectedNode<0||selectedNode>=nodes.size())selectedNode=0;
        persist();
        Intent permission=VpnService.prepare(this);
        if(permission!=null){startActivityForResult(permission,REQUEST_VPN);return;}
        startVpn();
    }
    @Override protected void onActivityResult(int request,int result,Intent data){
        super.onActivityResult(request,result,data);
        if(request==REQUEST_VPN){
            if(result==RESULT_OK)startVpn();
            else toast("Android не разрешил VPN");
        }
    }
    private void startVpn(){
        try{
            String config=VpnConfig.build(nodes.get(selectedNode),directDomains);
            Intent start=new Intent(this,CoreVpnService.class).setAction(CoreVpnService.START);
            start.putExtra("config",config);
            if(Build.VERSION.SDK_INT>=26)startForegroundService(start);
            else startService(start);
            status="Запускаю VPN...";
            log("Запрос на подключение отправлен");render();
        }catch(Exception error){toast("Ошибка конфигурации: "+error.getClass().getSimpleName());}
    }
    private void disconnect(){
        startService(new Intent(this,CoreVpnService.class).setAction(CoreVpnService.STOP));
        status="Отключение...";
        render();
    }
    private void checkEgress(){
        toast("Проверяю VPN-выход...");
        tasks.execute(()->{
            String country="недоступно";
            try{
                java.net.HttpURLConnection c=(java.net.HttpURLConnection)new java.net.URL(
                    "https://ipinfo.io/json").openConnection();
                c.setConnectTimeout(8000);c.setReadTimeout(8000);
                if(c.getResponseCode()==200){
                    byte[] bytes=new byte[4096];int n=c.getInputStream().read(bytes);
                    if(n>0)country=new JSONObject(new String(bytes,0,n,
                        java.nio.charset.StandardCharsets.UTF_8)).optString("country","?");
                }
                c.disconnect();
            }catch(Exception ignored){}
            String result=country;
            runOnUiThread(()->toast("Страна внешнего IP: "+result));
        });
    }
    private void checkUpdates(){
        if(busy)return;busy=true;toast("Проверяю GitHub Releases...");
        tasks.execute(()->{
            try{
                AndroidUpdates.Release release=AndroidUpdates.check();
                runOnUiThread(()->{
                    busy=false;
                    if(release==null){toast("Для Android новых версий нет");return;}
                    availableUpdate=release;
                    new AlertDialog.Builder(this).setTitle("Доступна версия "+release.version)
                        .setMessage("Скачать APK с GitHub и проверить SHA-256?")
                        .setNegativeButton("Позже",null)
                        .setPositiveButton("Скачать",(dialog,which)->downloadUpdate(release)).show();
                });
            }catch(Exception e){
                runOnUiThread(()->{busy=false;toast("Не удалось проверить GitHub Releases");});
            }
        });
    }
    private void downloadUpdate(AndroidUpdates.Release release){
        if(busy)return;busy=true;toast("Скачиваю и проверяю APK...");
        tasks.execute(()->{
            try{
                File apk=AndroidUpdates.download(this,release);
                runOnUiThread(()->{
                    busy=false;downloadedUpdate=apk;render();
                    new AlertDialog.Builder(this).setTitle("APK проверен")
                        .setMessage("SHA-256 совпадает. Android попросит подтверждение установки.")
                        .setNegativeButton("Позже",null)
                        .setPositiveButton("Установить",(dialog,which)->{
                            try{AndroidUpdates.install(this,apk);}
                            catch(Exception ex){toast(ex.getMessage());}
                        }).show();
                });
            }catch(Exception error){
                runOnUiThread(()->{busy=false;toast("Ошибка проверки APK. Установка отменена.");});
            }
        });
    }
}
