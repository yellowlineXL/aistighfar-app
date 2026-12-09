import Foundation
import UserNotifications

/// تخزين مشترك بين التطبيق والويدجت (App Group) — نفس منطق WidgetStore في أندرويد.
/// - base: عدد الاستغفار اليوم كما أرسله التطبيق آخر مرة (مع تاريخه).
/// - pending: ضغطات الويدجت التي لم يستلمها التطبيق بعد { "YYYY-MM-DD": count }.
/// عدد اليوم المعروض = base (إن كان لليوم نفسه) + pending لليوم.
enum TasbihShared {
    static let appGroup = "group.com.yellowline.tasbih"
    static let widgetKind = "TasbihWidget"

    static var defaults: UserDefaults {
        UserDefaults(suiteName: appGroup) ?? .standard
    }

    static func today() -> String {
        let f = DateFormatter()
        f.calendar = Calendar(identifier: .gregorian)
        f.locale = Locale(identifier: "en_US_POSIX")
        f.timeZone = .current
        f.dateFormat = "yyyy-MM-dd"
        return f.string(from: Date())
    }

    static func pending() -> [String: Int] {
        guard let raw = defaults.dictionary(forKey: "pending") else { return [:] }
        var out: [String: Int] = [:]
        for (k, v) in raw {
            if let n = v as? Int { out[k] = n } else if let n = v as? NSNumber { out[k] = n.intValue }
        }
        return out
    }

    static func total() -> Int {
        let d = defaults
        let day = today()
        let base = d.string(forKey: "base_day") == day ? d.integer(forKey: "base_count") : 0
        return base + (pending()[day] ?? 0)
    }

    /// يزيد العدد ويعيد المجموع الجديد لليوم.
    @discardableResult
    static func increment() -> Int {
        var p = pending()
        p[today(), default: 0] += 1
        defaults.set(p, forKey: "pending")
        return total()
    }

    /// يضيف تسبيحات من خارج التطبيق (الساعة) ليوم معيّن
    static func add(_ n: Int, day: String) {
        guard n > 0 else { return }
        var p = pending()
        p[day, default: 0] += n
        defaults.set(p, forKey: "pending")
    }

    /// يعيد ضغطات الويدجت غير المستلمة ويمسحها (يستدعيه التطبيق).
    static func drain() -> [String: Int] {
        let p = pending()
        defaults.removeObject(forKey: "pending")
        return p
    }

    static func setBase(day: String, count: Int, goal: Int, cycle: Int, text: String, reminders: [[String: Any]]) {
        let d = defaults
        d.set(day, forKey: "base_day")
        d.set(max(0, count), forKey: "base_count")
        d.set(max(0, goal), forKey: "goal")
        d.set(max(0, cycle), forKey: "cycle")
        d.set(text.isEmpty ? "أستغفر الله" : text, forKey: "text")
        d.set(reminders, forKey: "reminders")
        d.set(day, forKey: "reminders_day")
    }

    static func setLabels(locale: String?, left: String?, done: String?, tap: String?) {
        let d = defaults
        if let v = locale { d.set(v, forKey: "locale") }
        if let v = left { d.set(v, forKey: "label_left") }
        if let v = done { d.set(v, forKey: "label_done") }
        if let v = tap { d.set(v, forKey: "label_tap") }
    }

    static var goal: Int { defaults.integer(forKey: "goal") }
    static var text: String { defaults.string(forKey: "text") ?? "أستغفر الله" }
    static var locale: String { defaults.string(forKey: "locale") ?? "ar-SA" }
    static func label(_ key: String, _ fallback: String) -> String { defaults.string(forKey: key) ?? fallback }

    static var isRTL: Bool {
        let lang = locale.split(separator: "-").first.map(String.init) ?? "ar"
        return ["ar", "ur", "fa", "he"].contains(lang)
    }

    static func format(_ n: Int) -> String {
        let f = NumberFormatter()
        f.numberStyle = .decimal
        f.locale = Locale(identifier: locale)
        return f.string(from: NSNumber(value: n)) ?? String(n)
    }

    /// النص تحت العدد: باقي كم / حققت هدفك / اضغط للاستغفار
    static func subtitle(count: Int, goal: Int) -> String {
        if goal > 0 {
            if count >= goal { return label("label_done", "🎉 حققت هدفك اليوم") }
            return label("label_left", "باقي {n} من {goal}")
                .replacingOccurrences(of: "{n}", with: format(goal - count))
                .replacingOccurrences(of: "{goal}", with: format(goal))
        }
        return label("label_tap", "اضغط للاستغفار")
    }

    /// عند تحقيق الهدف من الويدجت: نلغي تذكيرات الاستغفار المتبقية لليوم كما يفعل التطبيق.
    static func cancelTodayReminders() {
        let d = defaults
        guard d.string(forKey: "reminders_day") == today() else { return }
        let list = d.array(forKey: "reminders") as? [[String: Any]] ?? []
        let now = Date().timeIntervalSince1970 * 1000
        let ids: [String] = list.compactMap { r in
            guard let at = (r["at"] as? NSNumber)?.doubleValue, at > now,
                  let id = (r["id"] as? NSNumber)?.intValue else { return nil }
            return String(id)
        }
        if !ids.isEmpty {
            UNUserNotificationCenter.current().removePendingNotificationRequests(withIdentifiers: ids)
        }
        d.set([[String: Any]](), forKey: "reminders")
    }
}
