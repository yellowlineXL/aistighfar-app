import Foundation

/// تخزين الساعة (مشترك بين تطبيق الساعة وتعقيدة وجه الساعة عبر App Group).
/// - phone*: آخر ما أرسله الجوال (عدد اليوم، الهدف، النص...).
/// - local: مجموع ضغطات الساعة لكل يوم (تراكمي) — يُرسل للجوال كما هو، فلا يُحسب مرتين.
/// - ack: آخر مجموع استلمه الجوال من الساعة لكل يوم.
/// عدد اليوم المعروض = عدد الجوال + (ضغطات الساعة − ما استلمه الجوال منها).
enum WatchStore {
    static let appGroup = "group.com.yellowline.tasbih"
    static let complicationKind = "TasbihComplication"

    static var d: UserDefaults { UserDefaults(suiteName: appGroup) ?? .standard }

    static func today() -> String {
        let f = DateFormatter()
        f.calendar = Calendar(identifier: .gregorian)
        f.locale = Locale(identifier: "en_US_POSIX")
        f.timeZone = .current
        f.dateFormat = "yyyy-MM-dd"
        return f.string(from: Date())
    }

    private static func dict(_ key: String) -> [String: Int] {
        guard let raw = d.dictionary(forKey: key) else { return [:] }
        var out: [String: Int] = [:]
        for (k, v) in raw {
            if let n = v as? Int { out[k] = n } else if let n = v as? NSNumber { out[k] = n.intValue }
        }
        return out
    }

    /// نحتفظ بآخر ٧ أيام فقط
    private static func trimmed(_ x: [String: Int]) -> [String: Int] {
        let keep = Set(x.keys.sorted().suffix(7))
        return x.filter { keep.contains($0.key) }
    }

    static func local(_ day: String) -> Int { dict("local")[day] ?? 0 }
    static func ack(_ day: String) -> Int { dict("ack")[day] ?? 0 }

    /// يضيف ضغطات الساعة ويعيد المجموع التراكمي لليوم
    @discardableResult
    static func addLocal(_ n: Int, day: String) -> Int {
        var x = dict("local")
        x[day, default: 0] += n
        d.set(trimmed(x), forKey: "local")
        return x[day] ?? 0
    }

    static func setAck(_ ack: [String: Int]) {
        var x = dict("ack")
        for (k, v) in ack where v > (x[k] ?? 0) { x[k] = v }
        d.set(trimmed(x), forKey: "ack")
    }

    /// يحفظ ما أرسله الجوال
    static func applyPhone(_ ctx: [String: Any]) {
        if let day = ctx["day"] as? String { d.set(day, forKey: "phone_day") }
        if let n = (ctx["count"] as? NSNumber)?.intValue { d.set(max(0, n), forKey: "phone_count") }
        if let n = (ctx["goal"] as? NSNumber)?.intValue { d.set(max(0, n), forKey: "goal") }
        if let n = (ctx["cycle"] as? NSNumber)?.intValue { d.set(max(0, n), forKey: "cycle") }
        for key in ["text", "locale", "labelLeft", "labelDone", "labelTap"] {
            if let v = ctx[key] as? String, !v.isEmpty { d.set(v, forKey: key) }
        }
        if let raw = ctx["ack"] as? [String: Any] {
            var a: [String: Int] = [:]
            for (k, v) in raw { if let n = (v as? NSNumber)?.intValue { a[k] = n } }
            setAck(a)
        }
    }

    static var goal: Int { d.integer(forKey: "goal") }
    static var cycle: Int { d.integer(forKey: "cycle") }
    static var text: String { d.string(forKey: "text") ?? "أستغفر الله" }
    static var locale: String { d.string(forKey: "locale") ?? "ar-SA" }

    static func count(day: String = today()) -> Int {
        let phone = d.string(forKey: "phone_day") == day ? d.integer(forKey: "phone_count") : 0
        return phone + max(0, local(day) - ack(day))
    }

    static func format(_ n: Int) -> String {
        let f = NumberFormatter()
        f.numberStyle = .decimal
        f.locale = Locale(identifier: locale)
        return f.string(from: NSNumber(value: n)) ?? String(n)
    }

    /// النص تحت العدد: باقي كم / حققت هدفك
    static func subtitle(count: Int) -> String {
        let g = goal
        if g > 0 {
            if count >= g { return d.string(forKey: "labelDone") ?? "🎉 حققت هدفك اليوم" }
            return (d.string(forKey: "labelLeft") ?? "باقي {n} من {goal}")
                .replacingOccurrences(of: "{n}", with: format(g - count))
                .replacingOccurrences(of: "{goal}", with: format(g))
        }
        return d.string(forKey: "labelTap") ?? "اضغط للاستغفار"
    }
}
