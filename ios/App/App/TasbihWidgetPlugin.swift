import Foundation
import UIKit
import Capacitor
import WidgetKit

/// جسر بين صفحة التطبيق وويدجت الآيفون (نفس واجهة إضافة أندرويد TasbihWidget).
@objc(TasbihWidgetPlugin)
public class TasbihWidgetPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "TasbihWidgetPlugin"
    public let jsName = "TasbihWidget"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "drain", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "update", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "info", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "requestPin", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "openNotificationSettings", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "openAppSettings", returnType: CAPPluginReturnPromise)
    ]

    public override func load() {
        NotificationCenter.default.addObserver(self, selector: #selector(externalChange),
                                               name: .tasbihExternalChange, object: nil)
    }

    @objc private func externalChange() {
        notifyListeners("external", data: [:])
    }

    /// الويدجت التفاعلي (الضغط عليه) يحتاج iOS 17 أو أحدث.
    private var supported: Bool {
        if #available(iOS 17.0, *) { return true }
        return false
    }

    @objc func drain(_ call: CAPPluginCall) {
        call.resolve(["counts": TasbihShared.drain()])
    }

    @objc func update(_ call: CAPPluginCall) {
        let day = call.getString("day") ?? TasbihShared.today()
        let reminders = (call.getArray("reminders") as? [[String: Any]]) ?? []
        TasbihShared.setBase(
            day: day,
            count: call.getInt("count") ?? 0,
            goal: call.getInt("goal") ?? 0,
            cycle: call.getInt("cycle") ?? 0,
            text: call.getString("text") ?? "أستغفر الله",
            reminders: reminders
        )
        TasbihShared.setLabels(
            locale: call.getString("locale"),
            left: call.getString("labelLeft"),
            done: call.getString("labelDone"),
            tap: call.getString("labelTap")
        )
        WidgetCenter.shared.reloadTimelines(ofKind: TasbihShared.widgetKind)
        WatchSync.shared.pushContext()
        call.resolve()
    }

    @objc func info(_ call: CAPPluginCall) {
        let supported = self.supported
        WidgetCenter.shared.getCurrentConfigurations { result in
            var installed = 0
            if case .success(let infos) = result {
                installed = infos.filter { $0.kind == TasbihShared.widgetKind }.count
            }
            call.resolve(["installed": installed, "canPin": false, "supported": supported, "platform": "ios"])
        }
    }

    /// iOS لا يسمح للتطبيق بإضافة الويدجت بنفسه — نعرض الخطوات للمستخدم.
    @objc func requestPin(_ call: CAPPluginCall) {
        call.resolve(["requested": false])
    }

    @objc func openNotificationSettings(_ call: CAPPluginCall) {
        openSettings(call)
    }

    @objc func openAppSettings(_ call: CAPPluginCall) {
        openSettings(call)
    }

    private func openSettings(_ call: CAPPluginCall) {
        DispatchQueue.main.async {
            if let url = URL(string: UIApplication.openSettingsURLString) {
                UIApplication.shared.open(url)
            }
            call.resolve()
        }
    }
}
