package com.yellowline.tasbih.wear;

import android.app.PendingIntent;
import android.content.Intent;
import androidx.wear.watchface.complications.data.ComplicationData;
import androidx.wear.watchface.complications.data.ComplicationType;
import androidx.wear.watchface.complications.data.LongTextComplicationData;
import androidx.wear.watchface.complications.data.PlainComplicationText;
import androidx.wear.watchface.complications.data.RangedValueComplicationData;
import androidx.wear.watchface.complications.data.ShortTextComplicationData;
import androidx.wear.watchface.complications.datasource.ComplicationDataSourceService;
import androidx.wear.watchface.complications.datasource.ComplicationRequest;

/** تقدّم الاستغفار اليوم على وجه الساعة. الضغط يفتح العداد. */
public class TasbihComplication extends ComplicationDataSourceService {

    @Override
    public void onComplicationRequest(ComplicationRequest request, ComplicationRequestListener listener) {
        try {
            listener.onComplicationData(build(request.getComplicationType(), WatchStore.count(this), WatchStore.goal(this)));
        } catch (Exception ignored) {}
    }

    @Override
    public ComplicationData getPreviewData(ComplicationType type) {
        return build(type, 67, 100);
    }

    private PlainComplicationText t(CharSequence s) {
        return new PlainComplicationText.Builder(s).build();
    }

    private ComplicationData build(ComplicationType type, int n, int goal) {
        String count = WatchStore.fmt(this, n);
        PlainComplicationText desc = t(getString(R.string.app_name) + " " + count);
        PendingIntent tap = PendingIntent.getActivity(this, 0, new Intent(this, MainActivity.class),
            PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        if (type == ComplicationType.RANGED_VALUE) {
            float max = goal > 0 ? goal : Math.max(n, 1);
            return new RangedValueComplicationData.Builder(Math.min(n, max), 0f, max, desc)
                .setText(t(count)).setTapAction(tap).build();
        }
        if (type == ComplicationType.SHORT_TEXT) {
            return new ShortTextComplicationData.Builder(t(count), desc)
                .setTitle(t(goal > 0 ? "/" + WatchStore.fmt(this, goal) : getString(R.string.today)))
                .setTapAction(tap).build();
        }
        if (type == ComplicationType.LONG_TEXT) {
            return new LongTextComplicationData.Builder(t(WatchStore.text(this) + " " + count), desc)
                .setTitle(t(WatchStore.subtitle(this))).setTapAction(tap).build();
        }
        return null;
    }
}
