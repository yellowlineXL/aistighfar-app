package com.yellowline.tasbih;

import android.content.Context;
import android.content.SharedPreferences;
import android.net.Uri;
import com.google.android.gms.wearable.DataEvent;
import com.google.android.gms.wearable.DataEventBuffer;
import com.google.android.gms.wearable.DataMap;
import com.google.android.gms.wearable.DataMapItem;
import com.google.android.gms.wearable.PutDataMapRequest;
import com.google.android.gms.wearable.Wearable;
import com.google.android.gms.wearable.WearableListenerService;
import org.json.JSONObject;

/**
 * مزامنة الجوال مع ساعة Wear OS عبر Data Layer.
 * الساعة ترسل /tasbih/watch {day, total} — مجموع تراكمي لليوم (لا يتكرر لو وصل مرتين).
 * الجوال يرسل /tasbih/phone بحالة اليوم والهدف والنصوص و ack (كم استلم من الساعة).
 * على الأجهزة بدون خدمات Google (هواوي) تفشل الاستدعاءات بهدوء.
 */
public class WearSync extends WearableListenerService {

    static final String PATH_WATCH = "/tasbih/watch";
    static final String PATH_PHONE = "/tasbih/phone";
    private static final String PREFS = "tasbih_wear";

    @Override
    public void onDataChanged(DataEventBuffer events) {
        boolean changed = false;
        for (DataEvent e : events) {
            if (e.getType() != DataEvent.TYPE_CHANGED) continue;
            Uri uri = e.getDataItem().getUri();
            if (!PATH_WATCH.equals(uri.getPath())) continue;
            DataMap m = DataMapItem.fromDataItem(e.getDataItem()).getDataMap();
            changed |= receive(this, m.getString("day", ""), m.getInt("total", 0));
        }
        if (changed) {
            TasbihWidget.refreshAll(this);
            TasbihWidgetPlugin.notifyExternal();
            push(this);
        }
    }

    /** يحسب الفرق عن آخر مجموع استلمناه لنفس اليوم ويضيفه. */
    static synchronized boolean receive(Context c, String day, int total) {
        if (day == null || day.isEmpty()) return false;
        SharedPreferences p = c.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        JSONObject seen;
        try {
            seen = new JSONObject(p.getString("seen", "{}"));
        } catch (Exception ex) {
            seen = new JSONObject();
        }
        int delta = total - seen.optInt(day, 0);
        if (delta <= 0) return false;
        try {
            seen.put(day, total);
            // نحتفظ بآخر ٧ أيام فقط
            if (seen.length() > 7) {
                java.util.List<String> keys = new java.util.ArrayList<>();
                java.util.Iterator<String> it = seen.keys();
                while (it.hasNext()) keys.add(it.next());
                java.util.Collections.sort(keys);
                for (int i = 0; i < keys.size() - 7; i++) seen.remove(keys.get(i));
            }
        } catch (Exception ignored) {}
        p.edit().putString("seen", seen.toString()).commit();
        int goal = WidgetStore.goal(c);
        int before = WidgetStore.total(c);
        WidgetStore.add(c, day, delta);
        if (day.equals(WidgetStore.today()) && goal > 0 && before < goal && WidgetStore.total(c) >= goal) {
            WidgetStore.cancelTodayReminders(c);
        }
        return true;
    }

    /** يرسل حالة اليوم للساعة. */
    static void push(Context c) {
        try {
            Context app = c.getApplicationContext();
            String day = WidgetStore.today();
            SharedPreferences p = app.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
            int ack = 0;
            try {
                ack = new JSONObject(p.getString("seen", "{}")).optInt(day, 0);
            } catch (Exception ignored) {}
            PutDataMapRequest req = PutDataMapRequest.create(PATH_PHONE);
            DataMap m = req.getDataMap();
            m.putString("day", day);
            m.putInt("count", WidgetStore.total(app));
            m.putInt("ack", ack);
            m.putInt("goal", WidgetStore.goal(app));
            m.putInt("cycle", WidgetStore.cycle(app));
            m.putString("text", WidgetStore.text(app));
            m.putString("locale", WidgetStore.label(app, "locale", "ar"));
            m.putString("labelLeft", WidgetStore.label(app, "label_left", "باقي"));
            m.putString("labelDone", WidgetStore.label(app, "label_done", "تم الهدف"));
            m.putString("labelTap", WidgetStore.label(app, "label_tap", "اضغط للاستغفار"));
            m.putLong("ts", System.currentTimeMillis());
            Wearable.getDataClient(app).putDataItem(req.asPutDataRequest().setUrgent());
        } catch (Throwable ignored) {
            // لا توجد خدمات Google Play أو لا توجد ساعة مرتبطة
        }
    }
}
