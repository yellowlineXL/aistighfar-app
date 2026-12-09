import Foundation
import WatchConnectivity
import WidgetKit

extension Notification.Name {
    /// وصلت تسبيحات من خارج التطبيق (الساعة) — يُبلَّغ بها صفحة التطبيق
    static let tasbihExternalChange = Notification.Name("TasbihExternalChange")
}

/// مزامنة الجوال مع تطبيق Apple Watch.
/// الساعة ترسل مجموع ضغطاتها التراكمي لكل يوم، والجوال يضيف الفرق فقط (فلا يتكرر العدّ)
/// ويرد بعدد اليوم والهدف وما استلمه منها.
final class WatchSync: NSObject, WCSessionDelegate {
    static let shared = WatchSync()

    func start() {
        guard WCSession.isSupported() else { return }
        WCSession.default.delegate = self
        WCSession.default.activate()
    }

    private var seen: [String: Int] {
        get {
            let raw = TasbihShared.defaults.dictionary(forKey: "watch_seen") ?? [:]
            var out: [String: Int] = [:]
            for (k, v) in raw { if let n = (v as? NSNumber)?.intValue { out[k] = n } }
            return out
        }
        set {
            let keep = Set(newValue.keys.sorted().suffix(7))
            TasbihShared.defaults.set(newValue.filter { keep.contains($0.key) }, forKey: "watch_seen")
        }
    }

    /// يرسل حالة اليوم للساعة (يُستدعى بعد كل تحديث من التطبيق)
    func pushContext() {
        let s = WCSession.default
        guard WCSession.isSupported(), s.activationState == .activated, s.isPaired, s.isWatchAppInstalled else { return }
        let d = TasbihShared.defaults
        let day = TasbihShared.today()
        var ctx: [String: Any] = [
            "day": day,
            "count": TasbihShared.total(),
            "goal": TasbihShared.goal,
            "cycle": d.integer(forKey: "cycle"),
            "text": TasbihShared.text,
            "locale": TasbihShared.locale,
            "ack": seen,
            "ts": Date().timeIntervalSince1970
        ]
        for (key, store) in [("labelLeft", "label_left"), ("labelDone", "label_done"), ("labelTap", "label_tap")] {
            if let v = d.string(forKey: store) { ctx[key] = v }
        }
        try? s.updateApplicationContext(ctx)
    }

    // MARK: WCSessionDelegate

    func session(_ session: WCSession, activationDidCompleteWith state: WCSessionActivationState, error: Error?) {
        pushContext()
    }

    func sessionDidBecomeInactive(_ session: WCSession) {}

    func sessionDidDeactivate(_ session: WCSession) {
        session.activate()
    }

    func sessionWatchStateDidChange(_ session: WCSession) {
        pushContext()
    }

    func session(_ session: WCSession, didReceiveUserInfo userInfo: [String: Any] = [:]) {
        guard let day = userInfo["day"] as? String,
              let total = (userInfo["total"] as? NSNumber)?.intValue else { return }
        var s = seen
        let delta = total - (s[day] ?? 0)
        if delta > 0 {
            let goal = TasbihShared.goal
            let before = day == TasbihShared.today() ? TasbihShared.total() : 0
            TasbihShared.add(delta, day: day)
            s[day] = total
            seen = s
            if day == TasbihShared.today(), goal > 0, before < goal, TasbihShared.total() >= goal {
                TasbihShared.cancelTodayReminders()
            }
            WidgetCenter.shared.reloadTimelines(ofKind: TasbihShared.widgetKind)
            DispatchQueue.main.async {
                NotificationCenter.default.post(name: .tasbihExternalChange, object: nil)
            }
        }
        pushContext()
    }
}
