package com.yellowline.tasbih.wear;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.View;

/** شاشة العداد: اضغط في أي مكان للاستغفار. */
public class MainActivity extends Activity {

    private CounterView view;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private float rotaryAcc = 0f;
    private long lastComplicationRefresh = 0;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        // لقطات المتجر فقط: am start ... --ez storeDemo true
        if (getIntent().getBooleanExtra("storeDemo", false)) {
            WatchStore.applyPhone(this, WatchStore.today(), 67, 0, 100, 33, null, null, null, null, null);
        }
        if (getIntent().getBooleanExtra("storeSettings", false)) {
            startActivity(new Intent(this, SettingsActivity.class));
        }
        view = new CounterView(this);
        view.setOnClickListener(v -> count(1));
        view.setOnLongClickListener(v -> {
            startActivity(new Intent(this, SettingsActivity.class));
            return true;
        });
        view.setOnGenericMotionListener(this::onRotary);
        view.setFocusable(true);
        view.setFocusableInTouchMode(true);
        setContentView(view);
    }

    @Override
    protected void onResume() {
        super.onResume();
        WatchSync.onChange = () -> ui.post(view::invalidate);
        WatchSync.pull(this);
        view.requestFocus();
        view.invalidate();
    }

    @Override
    protected void onPause() {
        super.onPause();
        WatchSync.onChange = null;
        WatchSync.refreshComplications(this);
    }

    /** إطار جالكسي ووتش الدوّار أو التاج: يحسب فقط إذا فعّل المستخدم الخيار. */
    private boolean onRotary(View v, MotionEvent e) {
        if (e.getAction() != MotionEvent.ACTION_SCROLL || !e.isFromSource(InputDevice.SOURCE_ROTARY_ENCODER)) return false;
        if (!WatchStore.handsFree(this)) return false;
        // نقرة إطار جالكسي ووتش = 1، التاج يعطي قيماً صغيرة فنجمعها حتى 1
        rotaryAcc += Math.abs(e.getAxisValue(MotionEvent.AXIS_SCROLL));
        if (rotaryAcc >= 1f) {
            rotaryAcc = 0f;
            count(1);
        }
        return true;
    }

    private void count(int n) {
        int goal = WatchStore.goal(this), cycle = WatchStore.cycle(this);
        int before = WatchStore.count(this);
        int total = WatchStore.tap(this, n);
        int after = WatchStore.count(this);
        if (goal > 0 && before < goal && after >= goal) vibrate(new long[] { 0, 60, 80, 120 });
        else if (cycle > 0 && after % cycle == 0) vibrate(new long[] { 0, 90 });
        else vibrate(new long[] { 0, 15 });
        view.invalidate();
        WatchSync.send(this, total);
        long now = System.currentTimeMillis();
        if (now - lastComplicationRefresh > 5000) {
            lastComplicationRefresh = now;
            WatchSync.refreshComplications(this);
        }
    }

    private void vibrate(long[] pattern) {
        try {
            Vibrator vb = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
            if (vb == null) return;
            if (Build.VERSION.SDK_INT >= 26) vb.vibrate(VibrationEffect.createWaveform(pattern, -1));
            else vb.vibrate(pattern, -1);
        } catch (Exception ignored) {}
    }

    /** الحلقة + النص + العدد + المتبقي. */
    static class CounterView extends View {
        private final Paint ringBg = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint ring = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint big = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint small = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint hint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF oval = new RectF();

        CounterView(Context c) {
            super(c);
            setBackgroundColor(Color.BLACK);
            ringBg.setStyle(Paint.Style.STROKE);
            ringBg.setColor(0xFF1F3A2B);
            ring.setStyle(Paint.Style.STROKE);
            ring.setStrokeCap(Paint.Cap.ROUND);
            ring.setColor(0xFF34C77B);
            big.setColor(Color.WHITE);
            big.setTextAlign(Paint.Align.CENTER);
            big.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD));
            small.setColor(0xFFCFE9DA);
            small.setTextAlign(Paint.Align.CENTER);
            hint.setColor(0xFF7A8F83);
            hint.setTextAlign(Paint.Align.CENTER);
        }

        @Override
        protected void onDraw(Canvas cv) {
            Context c = getContext();
            float w = getWidth(), h = getHeight(), s = Math.min(w, h);
            float stroke = s * 0.055f;
            ringBg.setStrokeWidth(stroke);
            ring.setStrokeWidth(stroke);
            float pad = stroke / 2 + s * 0.02f;
            oval.set((w - s) / 2 + pad, (h - s) / 2 + pad, (w + s) / 2 - pad, (h + s) / 2 - pad);
            cv.drawArc(oval, 0, 360, false, ringBg);
            int n = WatchStore.count(c), goal = WatchStore.goal(c);
            float frac = goal > 0 ? Math.min(1f, n / (float) goal) : 0f;
            if (frac > 0) cv.drawArc(oval, -90, 360 * frac, false, ring);

            small.setTextSize(s * 0.085f);
            cv.drawText(WatchStore.text(c), w / 2, h / 2 - s * 0.17f, small);
            big.setTextSize(s * 0.26f);
            cv.drawText(WatchStore.fmt(c, n), w / 2, h / 2 + s * 0.08f, big);
            small.setTextSize(s * 0.075f);
            cv.drawText(WatchStore.subtitle(c), w / 2, h / 2 + s * 0.22f, small);
            hint.setTextSize(s * 0.055f);
            cv.drawText(c.getString(R.string.hint_settings), w / 2, h / 2 + s * 0.33f, hint);
        }
    }
}
