package com.yellowline.tasbih.wear;

import android.content.ComponentName;
import android.content.Context;
import androidx.wear.watchface.complications.datasource.ComplicationDataSourceUpdateRequester;
import com.google.android.gms.wearable.DataEvent;
import com.google.android.gms.wearable.DataEventBuffer;
import com.google.android.gms.wearable.DataMap;
import com.google.android.gms.wearable.DataMapItem;
import com.google.android.gms.wearable.PutDataMapRequest;
import com.google.android.gms.wearable.Wearable;
import com.google.android.gms.wearable.WearableListenerService;

/** يستقبل حالة الجوال ويرسل له مجموع تسبيحات الساعة. */
public class WatchSync extends WearableListenerService {

    static final String PATH_WATCH = "/tasbih/watch";
    static final String PATH_PHONE = "/tasbih/phone";
    static Runnable onChange; // تحدّث شاشة العداد لو مفتوحة

    @Override
    public void onDataChanged(DataEventBuffer events) {
        for (DataEvent e : events) {
            if (e.getType() != DataEvent.TYPE_CHANGED) continue;
            if (!PATH_PHONE.equals(e.getDataItem().getUri().getPath())) continue;
            DataMap m = DataMapItem.fromDataItem(e.getDataItem()).getDataMap();
            apply(this, m);
        }
    }

    static void apply(Context c, DataMap m) {
        WatchStore.applyPhone(c, m.getString("day", ""), m.getInt("count", 0), m.getInt("ack", 0),
            m.getInt("goal", 100), m.getInt("cycle", 33), m.getString("text"), m.getString("locale"),
            m.getString("labelLeft"), m.getString("labelDone"), m.getString("labelTap"));
        refreshComplications(c);
        Runnable r = onChange;
        if (r != null) r.run();
    }

    /** يقرأ آخر حالة محفوظة من الجوال (عند فتح التطبيق). */
    static void pull(Context c) {
        Context app = c.getApplicationContext();
        try {
            Wearable.getDataClient(app).getDataItems().addOnSuccessListener(buf -> {
                try {
                    for (com.google.android.gms.wearable.DataItem item : buf) {
                        if (PATH_PHONE.equals(item.getUri().getPath())) {
                            apply(app, DataMapItem.fromDataItem(item).getDataMap());
                        }
                    }
                } finally {
                    buf.release();
                }
            });
        } catch (Throwable ignored) {}
    }

    static void send(Context c, int total) {
        try {
            PutDataMapRequest req = PutDataMapRequest.create(PATH_WATCH);
            req.getDataMap().putString("day", WatchStore.today());
            req.getDataMap().putInt("total", total);
            req.getDataMap().putLong("ts", System.currentTimeMillis());
            Wearable.getDataClient(c.getApplicationContext()).putDataItem(req.asPutDataRequest().setUrgent());
        } catch (Throwable ignored) {}
    }

    static void refreshComplications(Context c) {
        try {
            ComplicationDataSourceUpdateRequester
                .create(c.getApplicationContext(), new ComponentName(c, TasbihComplication.class))
                .requestUpdateAll();
        } catch (Throwable ignored) {}
    }
}
