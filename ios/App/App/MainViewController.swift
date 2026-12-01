import UIKit
import Capacitor

/// يسجّل إضافات التطبيق المحلية (غير الموجودة في npm).
class MainViewController: CAPBridgeViewController {
    override open func capacitorDidLoad() {
        bridge?.registerPluginInstance(TasbihWidgetPlugin())
    }
}
