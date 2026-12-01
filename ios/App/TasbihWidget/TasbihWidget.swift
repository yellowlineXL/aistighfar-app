import WidgetKit
import SwiftUI
import AppIntents

// ويدجت المسبحة للآيفون: اضغط على الدائرة للاستغفار بدون فتح التطبيق.
// الضغطات تُحفظ في التخزين المشترك ويستلمها التطبيق عند فتحه (drain).

struct IncrementIntent: AppIntent {
    static var title: LocalizedStringResource = "أستغفر الله"
    static var description = IntentDescription("زيادة عدّاد الاستغفار")
    static var openAppWhenRun: Bool = false

    func perform() async throws -> some IntentResult {
        let goal = TasbihShared.goal
        let before = TasbihShared.total()
        let after = TasbihShared.increment()
        if goal > 0 && before < goal && after >= goal {
            TasbihShared.cancelTodayReminders()
        }
        return .result()
    }
}

struct TasbihEntry: TimelineEntry {
    let date: Date
    let count: Int
    let goal: Int
    let text: String
    let subtitle: String
    let rtl: Bool

    static func current(_ date: Date = Date()) -> TasbihEntry {
        let count = TasbihShared.total()
        let goal = TasbihShared.goal
        return TasbihEntry(
            date: date,
            count: count,
            goal: goal,
            text: TasbihShared.text,
            subtitle: TasbihShared.subtitle(count: count, goal: goal),
            rtl: TasbihShared.isRTL
        )
    }

    static let preview = TasbihEntry(date: Date(), count: 33, goal: 100, text: "أستغفر الله", subtitle: "باقي ٦٧ من ١٠٠", rtl: true)
}

struct TasbihProvider: TimelineProvider {
    func placeholder(in context: Context) -> TasbihEntry { .preview }

    func getSnapshot(in context: Context, completion: @escaping (TasbihEntry) -> Void) {
        completion(context.isPreview ? .preview : .current())
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<TasbihEntry>) -> Void) {
        // تحديث بعد منتصف الليل بدقيقة: يبدأ عدّاد اليوم الجديد من الصفر
        let cal = Calendar.current
        let tomorrow = cal.startOfDay(for: cal.date(byAdding: .day, value: 1, to: Date()) ?? Date())
        let refresh = tomorrow.addingTimeInterval(60)
        completion(Timeline(entries: [.current()], policy: .after(refresh)))
    }
}

private let deepGreen = Color(red: 0.13, green: 0.30, blue: 0.13)
private let leafGreen = Color(red: 0.36, green: 0.62, blue: 0.33)
private let mint = Color(red: 0.86, green: 0.95, blue: 0.83)

struct ProgressRing: View {
    let count: Int
    let goal: Int
    let size: CGFloat

    private var progress: Double {
        guard goal > 0 else { return 0 }
        return min(1, Double(count) / Double(goal))
    }

    var body: some View {
        ZStack {
            Circle().stroke(Color.white.opacity(0.22), lineWidth: size * 0.075)
            if goal > 0 {
                Circle()
                    .trim(from: 0, to: progress)
                    .stroke(mint, style: StrokeStyle(lineWidth: size * 0.075, lineCap: .round))
                    .rotationEffect(.degrees(-90))
            }
            Circle()
                .fill(LinearGradient(colors: [leafGreen, deepGreen], startPoint: .top, endPoint: .bottom))
                .padding(size * 0.12)
            Text(TasbihShared.format(count))
                .font(.system(size: size * 0.26, weight: .bold, design: .rounded))
                .foregroundStyle(.white)
                .minimumScaleFactor(0.5)
                .lineLimit(1)
                .padding(.horizontal, size * 0.16)
                .contentTransition(.numericText())
        }
        .frame(width: size, height: size)
    }
}

struct TasbihWidgetView: View {
    @Environment(\.widgetFamily) var family
    let entry: TasbihEntry

    var body: some View {
        Group {
            if family == .systemMedium {
                HStack(spacing: 14) {
                    tapButton(size: 116)
                    VStack(alignment: .leading, spacing: 6) {
                        Text(entry.text)
                            .font(.system(size: 20, weight: .bold))
                            .foregroundStyle(.white)
                        Text(entry.subtitle)
                            .font(.system(size: 14, weight: .medium))
                            .foregroundStyle(mint)
                            .lineLimit(2)
                            .minimumScaleFactor(0.7)
                    }
                    Spacer(minLength: 0)
                }
            } else {
                VStack(spacing: 4) {
                    Text(entry.text)
                        .font(.system(size: 14, weight: .bold))
                        .foregroundStyle(.white)
                        .lineLimit(1)
                        .minimumScaleFactor(0.7)
                    tapButton(size: 92)
                    Text(entry.subtitle)
                        .font(.system(size: 11, weight: .medium))
                        .foregroundStyle(mint)
                        .lineLimit(1)
                        .minimumScaleFactor(0.6)
                }
            }
        }
        .environment(\.layoutDirection, entry.rtl ? .rightToLeft : .leftToRight)
    }

    private func tapButton(size: CGFloat) -> some View {
        Button(intent: IncrementIntent()) {
            ProgressRing(count: entry.count, goal: entry.goal, size: size)
        }
        .buttonStyle(.plain)
    }
}

struct TasbihWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: TasbihShared.widgetKind, provider: TasbihProvider()) { entry in
            TasbihWidgetView(entry: entry)
                .containerBackground(for: .widget) {
                    LinearGradient(colors: [Color(red: 0.20, green: 0.42, blue: 0.19), deepGreen],
                                   startPoint: .topLeading, endPoint: .bottomTrailing)
                }
        }
        .configurationDisplayName("مسبحة الاستغفار")
        .description("استغفر بضغطة من الشاشة الرئيسية بدون فتح التطبيق")
        .supportedFamilies([.systemSmall, .systemMedium])
    }
}

@main
struct TasbihWidgetBundle: WidgetBundle {
    var body: some Widget {
        TasbihWidget()
    }
}
