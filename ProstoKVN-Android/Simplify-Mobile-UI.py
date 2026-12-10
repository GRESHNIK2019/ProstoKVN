from pathlib import Path
p=Path(r"D:\VEGACRMP_DEV\tools\vega_vpn_client\ProstoKVN-Android\app\src\main\java\online\prostokvn\android\MainActivity.java")
s=p.read_text(encoding="utf-8-sig")
s=s.replace('private static final String[] TABS={"Обзор","Маршруты","Настройки","Журнал"};',
            'private static final String[] TABS={"VPN","Подписки","Ещё"};')
s=s.replace('private boolean dark=true, busy=false, receiverRegistered=false;',
'''private boolean dark=true, busy=false, receiverRegistered=false;
    private boolean editProfile=false, advancedFormat=false, showApps=false,
        showDomains=false, showUpdates=false, showJournal=false;
    private String importDraft="", importInfo="";
    private TextView importMessage;''')
start=s.index("    private void render(){")
end=s.index("    private int indexOfFormat(String id){",start)
new=r'''    private void render(){
        palette();
        base=col();
        base.setBackgroundColor(bg);
        setContentView(base);
        LinearLayout top=row();
        pad(top,16,9);
        top.setBackgroundColor(header);
        TextView power=text("⏻",24,true,mint);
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
        if(!importInfo.isEmpty())add(importer,importMessage,9);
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

'''
s=s[:start]+new+s[end:]
s=s.replace('if(nodes.isEmpty()){toast("Сначала добавь подписку");tab=2;render();return;}',
            'if(nodes.isEmpty()){toast("Сначала добавь подписку");tab=1;render();return;}')
p.write_text(s,encoding="utf-8")
print("SIMPLIFIED_TO_THREE_BOTTOM_TABS",len(s.splitlines()))
