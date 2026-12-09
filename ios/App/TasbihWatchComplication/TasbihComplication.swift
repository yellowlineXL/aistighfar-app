import SwiftUI
import WidgetKit

/// تعقيدة وجه الساعة: عدد اليوم وتقدّم الهدف. الضغط عليها يفتح المسبحة.
struct ComplicationEntry: TimelineEntry {
    let date: Date
    let count: Int
    let goal: Int
    let text: String
}

struct ComplicationProvider: TimelineProvider {
    func placeholder(in context: Context) -> ComplicationEntry {
        ComplicationEntry(date: Date(), count: 660, goal: 1000, text: "أستغفر الله")
    }

    func getSnapshot(in context: Context, completion: @escaping (ComplicationEntry) -> Void) {
        completion(current())
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<ComplicationEntry>) -> Void) {
        // بداية يوم جديد: العدد يرجع صفر
        let midnight = Calendar.current.startOfDay(for: Date().addingTimeInterval(86_400)).addingTimeInterval(5)
        let tomorrow = ComplicationEntry(date: midnight, count: WatchStore.count(day: dayKey(midnight)),
                                         goal: WatchStore.goal, text: WatchStore.text)
        completion(Timeline(entries: [current(), tomorrow], policy: .after(midnight)))
    }

    private func current() -> ComplicationEntry {
        ComplicationEntry(date: Date(), count: WatchStore.count(), goal: WatchStore.goal, text: WatchStore.text)
    }

    private func dayKey(_ date: Date) -> String {
        let f = DateFormatter()
        f.calendar = Calendar(identifier: .gregorian)
        f.locale = Locale(identifier: "en_US_POSIX")
        f.dateFormat = "yyyy-MM-dd"
        return f.string(from: date)
    }
}

struct ComplicationView: View {
    @Environment(\.widgetFamily) private var family
    let entry: ComplicationEntry

    private var short: String {
        let n = entry.count
        if n >= 10_000 { return "\(n / 1000)k" }
        return WatchStore.format(n)
    }

    private var fraction: Double {
        entry.goal > 0 ? min(1, Double(entry.count) / Double(entry.goal)) : 0
    }

    var body: some View {
        switch family {
        case .accessoryCircular:
            if entry.goal > 0 {
                Gauge(value: fraction) {
                    Text("📿")
                } currentValueLabel: {
                    Text(short).font(.system(size: 13, weight: .bold, design: .rounded)).minimumScaleFactor(0.5)
                }
                .gaugeStyle(.accessoryCircularCapacity)
            } else {
                ZStack {
                    AccessoryWidgetBackground()
                    Text(short).font(.system(size: 14, weight: .bold, design: .rounded)).minimumScaleFactor(0.5)
                }
            }
        case .accessoryCorner:
            Text(short)
                .font(.system(size: 16, weight: .bold, design: .rounded))
                .widgetLabel {
                    if entry.goal > 0 {
                        Gauge(value: fraction) { Text(entry.text) }
                    } else {
                        Text(entry.text)
                    }
                }
        case .accessoryInline:
            Text("📿 \(short) · \(entry.text)")
        default: // accessoryRectangular
            VStack(alignment: .leading, spacing: 2) {
                Text(entry.text).font(.headline).lineLimit(1)
                Text(short).font(.system(size: 22, weight: .bold, design: .rounded))
                if entry.goal > 0 {
                    ProgressView(value: fraction).tint(.green)
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
        }
    }
}

@main
struct TasbihComplication: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: WatchStore.complicationKind, provider: ComplicationProvider()) { entry in
            ComplicationView(entry: entry)
                .containerBackground(for: .widget) { Color.clear }
        }
        .configurationDisplayName("مسبحة الاستغفار")
        .description("عدد استغفارك اليوم وتقدّمك نحو الهدف")
        .supportedFamilies([.accessoryCircular, .accessoryCorner, .accessoryRectangular, .accessoryInline])
    }
}
