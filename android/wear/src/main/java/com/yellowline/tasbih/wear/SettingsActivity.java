package com.yellowline.tasbih.wear;

import android.app.Activity;
import android.graphics.Color;
import android.os.Bundle;
import android.util.TypedValue;
import android.view.Gravity;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Switch;
import android.widget.TextView;

/** الإعدادات: التسبيح بدون نظر (بالإطار الدوّار/التاج) — مطفأ افتراضياً. */
public class SettingsActivity extends Activity {

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        int pad = (int) (getResources().getDisplayMetrics().widthPixels * 0.12f);
        ScrollView sv = new ScrollView(this);
        sv.setBackgroundColor(Color.BLACK);
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER_HORIZONTAL);
        box.setPadding(pad, pad, pad, pad);

        TextView title = new TextView(this);
        title.setText(R.string.settings);
        title.setTextColor(Color.WHITE);
        title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        title.setGravity(Gravity.CENTER);
        box.addView(title);

        Switch sw = new Switch(this);
        sw.setText(R.string.hands_free);
        sw.setTextColor(Color.WHITE);
        sw.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        sw.setChecked(WatchStore.handsFree(this));
        sw.setPadding(0, pad / 2, 0, pad / 3);
        sw.setOnCheckedChangeListener((v, on) -> WatchStore.setHandsFree(this, on));
        box.addView(sw);

        TextView desc = new TextView(this);
        desc.setText(R.string.hands_free_desc);
        desc.setTextColor(0xFFAAB8B0);
        desc.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
        box.addView(desc);

        sv.addView(box);
        setContentView(sv);
    }
}
