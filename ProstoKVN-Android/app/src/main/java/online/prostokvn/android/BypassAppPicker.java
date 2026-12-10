package online.prostokvn.android;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.BaseAdapter;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ListView;
import android.widget.TextView;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

/** Android app-level bypass picker. Only confirmed selection is persisted. */
public final class BypassAppPicker {
    private BypassAppPicker() {}

    public interface SaveListener {
        void onSave(Set<String> packages);
    }

    static final class Item {
        final String label;
        final String packageId;
        Item(String label, String packageId) {
            this.label=label;
            this.packageId=packageId;
        }
    }

    public static void show(Activity activity, Set<String> current, SaveListener callback) {
        PackageManager pm=activity.getPackageManager();
        Intent launcher=new Intent(Intent.ACTION_MAIN);
        launcher.addCategory(Intent.CATEGORY_LAUNCHER);
        List<ResolveInfo> resolved=pm.queryIntentActivities(launcher,0);
        HashMap<String,Item> unique=new HashMap<>();
        for(ResolveInfo info:resolved) {
            if(info.activityInfo==null) continue;
            String packageId=info.activityInfo.packageName;
            if(packageId==null||packageId.equals(activity.getPackageName()))continue;
            CharSequence appLabel=info.loadLabel(pm);
            String label=appLabel==null?packageId:appLabel.toString();
            unique.putIfAbsent(packageId,new Item(label,packageId));
        }
        // Keep user-selected packages visible even if the app no longer exposes a launcher.
        for(String packageId:current) {
            if(!packageId.equals(activity.getPackageName()))
                unique.putIfAbsent(packageId,new Item(packageId,packageId));
        }
        ArrayList<Item> all=new ArrayList<>(unique.values());
        all.sort(Comparator.comparing((Item x)->x.label.toLowerCase(Locale.ROOT))
            .thenComparing(x->x.packageId));
        Set<String> pending=new HashSet<>(current);

        LinearLayout layout=new LinearLayout(activity);
        layout.setOrientation(LinearLayout.VERTICAL);
        int pad=(int)(activity.getResources().getDisplayMetrics().density*12);
        layout.setPadding(pad,pad,pad,pad);
        TextView explanation=new TextView(activity);
        explanation.setText("Отмеченные приложения будут работать напрямую, без VPN. " +
            "Изменения вступят в силу после переподключения.");
        explanation.setTextSize(13f);
        layout.addView(explanation,new LinearLayout.LayoutParams(-1,-2));

        EditText search=new EditText(activity);
        search.setSingleLine(true);
        search.setHint("Поиск приложения или имени пакета");
        search.setTextSize(14f);
        layout.addView(search,new LinearLayout.LayoutParams(-1,-2));

        ListView list=new ListView(activity);
        ArrayList<Item> visible=new ArrayList<>(all);
        BaseAdapter adapter=new BaseAdapter(){
            @Override public int getCount(){return visible.size();}
            @Override public Object getItem(int position){return visible.get(position);}
            @Override public long getItemId(int position){return position;}
            @Override public View getView(int position,View recycled,ViewGroup parent){
                Item item=visible.get(position);
                LinearLayout line=new LinearLayout(activity);
                line.setOrientation(LinearLayout.HORIZONTAL);
                line.setGravity(Gravity.CENTER_VERTICAL);
                line.setPadding(pad/2,pad/2,pad/2,pad/2);
                CheckBox check=new CheckBox(activity);
                check.setChecked(pending.contains(item.packageId));
                check.setClickable(false);
                check.setFocusable(false);
                line.addView(check,new LinearLayout.LayoutParams(
                    (int)(48*activity.getResources().getDisplayMetrics().density),-2));
                LinearLayout labels=new LinearLayout(activity);
                labels.setOrientation(LinearLayout.VERTICAL);
                TextView title=new TextView(activity);
                title.setText(item.label);title.setTextSize(14f);
                TextView packageText=new TextView(activity);
                packageText.setText(item.packageId);packageText.setTextSize(11f);
                labels.addView(title);
                labels.addView(packageText);
                line.addView(labels,new LinearLayout.LayoutParams(0,-2,1));
                line.setMinimumHeight((int)(58*activity.getResources().getDisplayMetrics().density));
                return line;
            }
        };
        list.setAdapter(adapter);
        list.setOnItemClickListener((parent,view,position,id)->{
            Item item=visible.get(position);
            if(!pending.add(item.packageId)) pending.remove(item.packageId);
            adapter.notifyDataSetChanged();
        });
        layout.addView(list,new LinearLayout.LayoutParams(-1,0,1));

        search.addTextChangedListener(new TextWatcher(){
            @Override public void beforeTextChanged(CharSequence s,int start,int count,int after){}
            @Override public void onTextChanged(CharSequence s,int start,int before,int count){
                String query=s.toString().toLowerCase(Locale.ROOT).trim();
                visible.clear();
                for(Item item:all)if(item.label.toLowerCase(Locale.ROOT).contains(query)
                    ||item.packageId.toLowerCase(Locale.ROOT).contains(query))
                    visible.add(item);
                adapter.notifyDataSetChanged();
            }
            @Override public void afterTextChanged(Editable s){}
        });

        AlertDialog dialog=new AlertDialog.Builder(activity)
            .setTitle("Приложения в обход VPN")
            .setView(layout)
            .setNegativeButton("Отмена",null)
            .setPositiveButton("Сохранить",(d,which)->callback.onSave(new HashSet<>(pending)))
            .create();
        dialog.setOnShowListener(ignored->{
            if(dialog.getWindow()!=null)
                dialog.getWindow().setLayout(ViewGroup.LayoutParams.MATCH_PARENT,
                    (int)(activity.getResources().getDisplayMetrics().heightPixels*0.78f));
        });
        dialog.show();
        if(dialog.getWindow()!=null)
            dialog.getWindow().setLayout(ViewGroup.LayoutParams.MATCH_PARENT,
                (int)(activity.getResources().getDisplayMetrics().heightPixels*0.78f));
    }
}
