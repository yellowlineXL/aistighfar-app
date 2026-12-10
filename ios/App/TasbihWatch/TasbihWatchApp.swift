import SwiftUI
import WatchKit
import WatchConnectivity
import WidgetKit

@main
struct TasbihWatchApp: App {
    @StateObject private var model = WatchModel()

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(model)
        }
    }
}

/// حالة الساعة + المزامنة مع الجوال عبر WatchConnectivity.
final class WatchModel: NSObject, ObservableObject, WCSessionDelegate {
    @Published private(set) var count = 0
    @Published private(set) var goal = 0
    @Published private(set) var text = "أستغفر الله"
    @Published private(set) var subtitle = ""

    private var lastComplicationReload = Date.distantPast
    private var pendingReload: DispatchWorkItem?

    override init() {
        super.init()
        // لقطات المتجر فقط: xcrun simctl launch ... -storeDemo
        if ProcessInfo.processInfo.arguments.contains("-storeDemo") {
            let d = WatchStore.d
            d.set(WatchStore.today(), forKey: "phone_day")
            d.set(67, forKey: "phone_count")
            d.set(100, forKey: "goal")
            d.set(33, forKey: "cycle")
        }
        refresh()
        if WCSession.isSupported() {
            WCSession.default.delegate = self
            WCSession.default.activate()
        }
    }

    var progress: Double {
        goal > 0 ? min(1, Double(count) / Double(goal)) : 0
    }

    func refresh() {
        let c = WatchStore.count()
        count = c
        goal = WatchStore.goal
        text = WatchStore.text
        subtitle = WatchStore.subtitle(count: c)
    }

    /// تسبيحة (أو أكثر من التاج الرقمي)
    func tap(_ n: Int = 1) {
        guard n > 0 else { return }
        let day = WatchStore.today()
        let before = WatchStore.count(day: day)
        let total = WatchStore.addLocal(n, day: day)
        refresh()
        haptic(from: before, to: count)
        send(day: day, total: total)
        reloadComplication()
    }

    /// اهتزاز خفيف لكل تسبيحة، ومميز عند كل دورة (٣٣ أو ١٠٠) وعند تحقيق الهدف
    private func haptic(from old: Int, to new: Int) {
        let device = WKInterfaceDevice.current()
        let g = WatchStore.goal
        if g > 0 && old < g && new >= g {
            device.play(.success)
            return
        }
        let cycle = WatchStore.cycle > 0 ? WatchStore.cycle : 33
        if new / cycle > old / cycle {
            device.play(.notification)
        } else {
            device.play(.click)
        }
    }

    /// نرسل المجموع التراكمي لليوم (يُستبدل الأقدم في الطابور، فلا يتكرر العدّ)
    private func send(day: String, total: Int) {
        let s = WCSession.default
        guard WCSession.isSupported(), s.activationState == .activated else { return }
        for t in s.outstandingUserInfoTransfers where (t.userInfo["day"] as? String) == day {
            t.cancel()
        }
        s.transferUserInfo(["day": day, "total": total])
    }

    /// إعادة رسم وجه الساعة (بحد أقصى مرة كل ثانيتين)
    private func reloadComplication() {
        pendingReload?.cancel()
        let work = DispatchWorkItem { [weak self] in
            self?.lastComplicationReload = Date()
            WidgetCenter.shared.reloadTimelines(ofKind: WatchStore.complicationKind)
        }
        pendingReload = work
        let wait = max(0, 2 - Date().timeIntervalSince(lastComplicationReload))
        DispatchQueue.main.asyncAfter(deadline: .now() + wait, execute: work)
    }

    // MARK: WCSessionDelegate

    func session(_ session: WCSession, activationDidCompleteWith state: WCSessionActivationState, error: Error?) {
        let ctx = session.receivedApplicationContext
        DispatchQueue.main.async {
            if !ctx.isEmpty { WatchStore.applyPhone(ctx) }
            self.refresh()
            // نعيد إرسال ضغطات اليوم في حال لم تصل
            let day = WatchStore.today()
            let total = WatchStore.local(day)
            if total > WatchStore.ack(day) { self.send(day: day, total: total) }
        }
    }

    func session(_ session: WCSession, didReceiveApplicationContext ctx: [String: Any]) {
        DispatchQueue.main.async {
            WatchStore.applyPhone(ctx)
            self.refresh()
            self.reloadComplication()
        }
    }
}
