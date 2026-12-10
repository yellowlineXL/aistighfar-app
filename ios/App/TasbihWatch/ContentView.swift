import SwiftUI

/// صفحتان: المسبحة، والإعدادات (اسحب لليسار).
struct ContentView: View {
    @State private var page = ProcessInfo.processInfo.arguments.contains("-storeSettings") ? 1 : 0
    var body: some View {
        TabView(selection: $page) {
            CounterView().tag(0)
            SettingsView().tag(1)
        }
        .tabViewStyle(.page)
        .environment(\.layoutDirection, .rightToLeft)
    }
}

/// شاشة المسبحة: اضغط في أي مكان للتسبيح.
/// «التسبيح بدون نظر» (اختياري من الإعدادات): التاج الرقمي والنقر المزدوج بالإصبعين.
struct CounterView: View {
    @EnvironmentObject var model: WatchModel
    @AppStorage("handsFree", store: UserDefaults(suiteName: WatchStore.appGroup)) private var handsFree = false
    @State private var crown: Double = 0
    @State private var lastStep = 0
    @Environment(\.scenePhase) private var phase

    private let green = Color(red: 0.36, green: 0.72, blue: 0.42)
    private let gold = Color(red: 0.93, green: 0.76, blue: 0.36)

    var body: some View {
        Button {
            model.tap()
        } label: {
            ZStack {
                Circle()
                    .stroke(green.opacity(0.22), lineWidth: 9)
                Circle()
                    .trim(from: 0, to: model.progress)
                    .stroke(model.progress >= 1 ? gold : green,
                            style: StrokeStyle(lineWidth: 9, lineCap: .round))
                    .rotationEffect(.degrees(-90))
                    .animation(.easeOut(duration: 0.25), value: model.progress)
                VStack(spacing: 2) {
                    Text(model.text)
                        .font(.system(size: 14, weight: .semibold))
                        .foregroundStyle(green)
                        .lineLimit(1)
                        .minimumScaleFactor(0.6)
                    Text(WatchStore.format(model.count))
                        .font(.system(size: 40, weight: .bold, design: .rounded))
                        .monospacedDigit()
                        .contentTransition(.numericText())
                        .animation(.snappy(duration: 0.15), value: model.count)
                    Text(model.subtitle)
                        .font(.system(size: 11))
                        .foregroundStyle(.secondary)
                        .lineLimit(2)
                        .multilineTextAlignment(.center)
                        .minimumScaleFactor(0.7)
                }
                .padding(.horizontal, 14)
            }
            .padding(4)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .modifier(HandsFree(enabled: handsFree, crown: $crown))
        .onChange(of: crown) { _, value in
            let step = Int(value.rounded(.down))
            if handsFree && step > lastStep { model.tap(step - lastStep) }
            lastStep = step
        }
        .onChange(of: phase) { _, p in
            if p == .active { model.refresh() }
        }
    }
}

/// صفحة الإعدادات
struct SettingsView: View {
    @AppStorage("handsFree", store: UserDefaults(suiteName: WatchStore.appGroup)) private var handsFree = false

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 10) {
                Toggle(isOn: $handsFree) {
                    Text("التسبيح بدون نظر").font(.system(size: 15, weight: .semibold))
                }
                Text(handsFree
                     ? "مفعّل: كل تكة في التاج الجانبي تسبيحة، والنقر المزدوج بالإصبعين يسبّح أيضاً."
                     : "عند التفعيل: تسبّح بتدوير التاج الجانبي أو بالنقر المزدوج بالإصبعين بدون لمس الشاشة.")
                    .font(.system(size: 12))
                    .foregroundStyle(.secondary)
            }
            .padding(.horizontal, 4)
        }
    }
}

/// التاج الرقمي + النقر المزدوج — فقط إذا فعّلها المستخدم
private struct HandsFree: ViewModifier {
    let enabled: Bool
    @Binding var crown: Double

    func body(content: Content) -> some View {
        if enabled {
            content
                .modifier(DoubleTapShortcut())
                .focusable()
                .digitalCrownRotation($crown, from: -1_000_000, through: 1_000_000, by: 1,
                                      sensitivity: .low, isContinuous: true, isHapticFeedbackEnabled: false)
        } else {
            content
        }
    }
}

/// النقر المزدوج (Double Tap) في watchOS 11 وما بعده
private struct DoubleTapShortcut: ViewModifier {
    func body(content: Content) -> some View {
        if #available(watchOS 11.0, *) {
            content.handGestureShortcut(.primaryAction)
        } else {
            content
        }
    }
}
