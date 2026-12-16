package com.yellowline.tasbih.wear;

import android.content.Context;
import android.content.SharedPreferences;
import java.text.NumberFormat;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Date;
import java.util.Iterator;
import java.util.List;
import java.util.Locale;
import org.json.JSONObject;

/**
 * حالة الساعة:
 * local {day: مجموع تراكمي لتسبيحات الساعة}، ack {day: كم استلم الجوال منها}.
 * عدد اليوم = عدد الجوال (لو لنفس اليوم) + (local - ack) أي ما لم يصل الجوال بعد.
 */
final class WatchStore {

    private WatchStore() {}

    static SharedPreferences p(Context c) {
        return c.getApplicationContext().getSharedPreferences("tasbih_watch", Context.MODE_PRIVATE);
    }

    static String today() {
        return new SimpleDateFormat("yyyy-MM-dd", Locale.US).format(new Date());
    }

    private static JSONObject obj(SharedPreferences p, String k) {
        try {
            return new JSONObject(p.getString(k, "{}"));
        } catch (Exception e) {
            return new JSONObject();
        }
    }

    private static void trim(JSONObject o) {
        if (o.length() <= 7) return;
        List<String> keys = new ArrayList<>();
        Iterator<String> it = o.keys();
        while (it.hasNext()) keys.add(it.next());
        Collections.sort(keys);
        for (int i = 0; i < keys.size() - 7; i++) o.remove(keys.get(i));
    }

    static synchronized int local(Context c, String day) {
        return obj(p(c), "local").optInt(day, 0);
    }

    static synchronized int count(Context c) {
        SharedPreferences p = p(c);
        String d = today();
        int phone = d.equals(p.getString("phone_day", "")) ? p.getInt("phone_count", 0) : 0;
        int unsent = Math.max(0, obj(p, "local").optInt(d, 0) - obj(p, "ack").optInt(d, 0));
        return phone + unsent;
    }

    /** يضيف تسبيحة ويعيد مجموع الساعة التراكمي لليوم. */
    static synchronized int tap(Context c, int n) {
        SharedPreferences p = p(c);
        JSONObject local = obj(p, "local");
        String d = today();
        int total = local.optInt(d, 0) + n;
        try {
            local.put(d, total);
            trim(local);
        } catch (Exception ignored) {}
        p.edit().putString("local", local.toString()).commit();
        return total;
    }

    static synchronized void applyPhone(Context c, String day, int count, int ack, int goal, int cycle,
                                        String text, String locale, String left, String done, String tapLabel) {
        SharedPreferences p = p(c);
        JSONObject a = obj(p, "ack");
        try {
            if (ack > a.optInt(day, 0)) a.put(day, ack);
            trim(a);
        } catch (Exception ignored) {}
        SharedPreferences.Editor e = p.edit()
            .putString("ack", a.toString())
            .putString("phone_day", day)
            .putInt("phone_count", Math.max(0, count))
            .putInt("goal", Math.max(0, goal))
            .putInt("cycle", cycle > 0 ? cycle : 33);
        if (text != null && !text.isEmpty()) e.putString("text", text);
        if (locale != null) e.putString("locale", locale);
        if (left != null) e.putString("label_left", left);
        if (done != null) e.putString("label_done", done);
        if (tapLabel != null) e.putString("label_tap", tapLabel);
        e.commit();
    }

    static int goal(Context c) { return p(c).getInt("goal", 100); }
    static int cycle(Context c) { return p(c).getInt("cycle", 33); }
    static String text(Context c) { return p(c).getString("text", c.getString(R.string.default_text)); }
    static String label(Context c, String k, int res) { return p(c).getString(k, c.getString(res)); }
    static boolean handsFree(Context c) { return p(c).getBoolean("hands_free", false); }
    static void setHandsFree(Context c, boolean v) { p(c).edit().putBoolean("hands_free", v).apply(); }

    static Locale numberLocale(Context c) {
        String l = p(c).getString("locale", Locale.getDefault().getLanguage());
        return "ar".equals(l) ? new Locale("ar") : Locale.US;
    }

    static String fmt(Context c, int n) {
        return NumberFormat.getIntegerInstance(numberLocale(c)).format(n);
    }

    static String subtitle(Context c) {
        int goal = goal(c), n = count(c);
        if (goal <= 0) return label(c, "label_tap", R.string.tap);
        if (n >= goal) return label(c, "label_done", R.string.done) + " ✓";
        return label(c, "label_left", R.string.left) + " " + fmt(c, goal - n);
    }
}
