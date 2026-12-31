import CryptoKit
import EventKit
import Foundation

enum PlannerKind: String, CaseIterable, Sendable {
    case events, reminders

    fileprivate var entity: EKEntityType { self == .events ? .event : .reminder }
}

struct PlannerCalendar: Identifiable, Sendable {
    let id: String
    let name: String

    // Account titles disambiguate the picker only. Selection still uses the
    // calendar identifier, and account names never enter collected records.
    static func distinguish(_ calendars: [(id: String, title: String, account: String)]) -> [Self] {
        let titles = Dictionary(grouping: calendars, by: \.title)
        let labels = calendars.map { row in
            (titles[row.title]?.count ?? 0) > 1 && !row.account.isEmpty
                ? row.title + " · " + row.account : row.title
        }
        let counts = Dictionary(grouping: labels, by: { $0 }).mapValues(\.count)
        var seen = [String: Int]()
        return zip(calendars, labels).map { row, label in
            seen[label, default: 0] += 1
            let name = counts[label] == 1 ? label : "\(label) (\(seen[label, default: 0]))"
            return Self(id: row.id, name: name)
        }.sorted { $0.name.localizedStandardCompare($1.name) == .orderedAscending }
    }
}

struct PlannerRecord: Sendable, Equatable {
    let id: String
    let title: String
    let occurred: Date
    let text: String
}

private enum PlannerFailure: LocalizedError {
    case access, selection, unavailable

    var errorDescription: String? {
        switch self {
        case .access: "请在系统设置中允许 PersonOS 读取所选来源。"
        case .selection: "选中的日历或清单已不可用，请重新选择。"
        case .unavailable: "本次读取未完成，请稍后重试。"
        }
    }
}

/// Calendar arithmetic follows local midnights, including weeks with a daylight-saving transition.
struct PlannerWindow: Sendable {
    let ids: Set<String>
    let now, start, end: Date
    let calendar: Calendar

    init(ids: Set<String>, now: Date, zone: TimeZone = .current) throws {
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = zone
        let today = calendar.startOfDay(for: now)
        guard let start = calendar.date(byAdding: .day, value: -7, to: today),
              let end = calendar.date(byAdding: .day, value: 15, to: today) else { throw PlannerFailure.unavailable }
        self.ids = ids
        self.now = now
        self.start = start
        self.end = end
        self.calendar = calendar
    }

    private func stamp(_ date: Date, allDay: Bool = false) -> String {
        let format = Date.ISO8601FormatStyle(timeZone: calendar.timeZone).year().month().day()
        return allDay ? date.formatted(format) + " 全天" : date.formatted(format.dateTimeSeparator(.space).time(includingFractionalSeconds: false))
    }

    private func record(_ kind: PlannerKind, _ list: String, _ item: String, _ occurrence: Date?,
                        _ title: String?, _ occurred: Date, _ text: String) -> PlannerRecord {
        // External event IDs are shared across occurrences and may repeat across calendars.
        let original = occurrence.map { String($0.timeIntervalSince1970) } ?? ""
        let key = [kind.rawValue, list, item, original].joined(separator: "\u{0}")
        let digest = SHA256.hash(data: Data(key.utf8)).map { String(format: "%02x", $0) }.joined()
        let label = (title ?? "").split(whereSeparator: \.isWhitespace).joined(separator: " ")
        let fallback = kind == .events ? "无标题日程" : "无标题提醒"
        return PlannerRecord(id: digest, title: label.isEmpty ? fallback : String(label.prefix(256)),
                             occurred: occurred, text: text)
    }

    func event(list: String, item: String, title: String?, from: Date, to: Date,
               allDay: Bool, occurrence: Date?) -> PlannerRecord? {
        guard ids.contains(list), !item.isEmpty, from < end, to >= from,
              to > start || from == start else { return nil }
        let range: String
        if allDay {
            // EventKit's end date for an all-day event is exclusive.
            let first = stamp(from, allDay: true)
            let last = stamp(max(from, to.addingTimeInterval(-1)), allDay: true)
            range = first == last ? first : first + " — " + last
        } else {
            range = stamp(from) + " — " + stamp(to)
        }
        return record(.events, list, item, occurrence, title, from, range)
    }

    func reminder(list: String, item: String, title: String?, due: DateComponents?,
                  completed: Bool, finished: Date?) -> PlannerRecord? {
        guard ids.contains(list), !item.isEmpty else { return nil }
        if completed {
            guard let finished, finished >= start, finished <= now else { return nil }
            return record(.reminders, list, item, nil, title, finished, "已完成 · " + stamp(finished))
        }
        guard var due, due.year != nil, due.month != nil, due.day != nil else { return nil }
        var source = calendar
        // Date-only reminders float with the local day. A timed item can carry another time zone.
        if due.hour == nil { due.timeZone = nil }
        if let zone = due.timeZone { source.timeZone = zone }
        guard due.isValidDate(in: source), let when = source.date(from: due),
              when >= start, when < end else { return nil }
        return record(.reminders, list, item, nil, title, when, "待完成 · 到期 " + stamp(when, allDay: due.hour == nil))
    }

    func closest(_ values: [PlannerRecord]) -> [PlannerRecord] {
        let unique = Dictionary(values.map { ($0.id, $0) }, uniquingKeysWith: { _, new in new })
        return Array(unique.values.sorted {
            let lhs = abs($0.occurred.timeIntervalSince(now))
            let rhs = abs($1.occurred.timeIntervalSince(now))
            return lhs == rhs ? $0.id < $1.id : lhs < rhs
        }.prefix(500))
    }
}

/// The synchronous event query runs off the UI actor. EventKit objects stay in their owning store.
private actor PlannerQuery {
    private let store = EKEventStore()

    func records(_ kind: PlannerKind, window: PlannerWindow) async throws -> [PlannerRecord] {
        try Task.checkCancellation()
        let lists = store.calendars(for: kind.entity).filter { window.ids.contains($0.calendarIdentifier) }
        guard !lists.isEmpty, Set(lists.map(\.calendarIdentifier)) == window.ids else { throw PlannerFailure.selection }
        switch kind {
        case .events:
            let predicate = store.predicateForEvents(withStart: window.start, end: window.end, calendars: lists)
            return window.closest(store.events(matching: predicate).compactMap { event in
                guard event.status != .canceled, let list = event.calendar?.calendarIdentifier,
                      let start = event.startDate, let end = event.endDate else { return nil }
                let recurring = event.isDetached || event.hasRecurrenceRules
                return window.event(list: list, item: event.calendarItemExternalIdentifier ?? event.calendarItemIdentifier,
                                    title: event.title, from: start, to: end, allDay: event.isAllDay,
                                    occurrence: recurring ? (event.occurrenceDate ?? start) : nil)
            })
        case .reminders:
            let due = store.predicateForIncompleteReminders(withDueDateStarting: window.start, ending: window.end,
                                                            calendars: lists)
            let finished = store.predicateForCompletedReminders(withCompletionDateStarting: window.start,
                                                                ending: window.now, calendars: lists)
            var rows = try await fetch(due, window: window)
            try Task.checkCancellation()
            rows += try await fetch(finished, window: window)
            return window.closest(rows)
        }
    }

    private func fetch(_ predicate: NSPredicate, window: PlannerWindow) async throws -> [PlannerRecord] {
        try await withCheckedThrowingContinuation { continuation in
            store.fetchReminders(matching: predicate) { reminders in
                guard let reminders else {
                    continuation.resume(throwing: PlannerFailure.unavailable)
                    return
                }
                let rows = reminders.compactMap { reminder -> PlannerRecord? in
                    guard let list = reminder.calendar?.calendarIdentifier else { return nil }
                    return window.reminder(list: list, item: reminder.calendarItemIdentifier,
                                           title: reminder.title, due: reminder.dueDateComponents,
                                           completed: reminder.isCompleted, finished: reminder.completionDate)
                }
                continuation.resume(returning: rows)
            }
        }
    }
}

@MainActor final class PlannerReader {
    private lazy var store = EKEventStore()

    func authorized(_ kind: PlannerKind) -> Bool {
        EKEventStore.authorizationStatus(for: kind.entity) == .fullAccess
    }

    func request(_ kind: PlannerKind) async throws -> Bool {
        if authorized(kind) { return true }
        let allowed = switch kind {
        case .events: try await store.requestFullAccessToEvents()
        case .reminders: try await store.requestFullAccessToReminders()
        }
        return allowed && authorized(kind)
    }

    func calendars(_ kind: PlannerKind) -> [PlannerCalendar] {
        guard authorized(kind) else { return [] }
        return PlannerCalendar.distinguish(store.calendars(for: kind.entity).map {
            (id: $0.calendarIdentifier, title: $0.title, account: $0.source?.title ?? "")
        })
    }

    func read(_ kind: PlannerKind, ids: Set<String>, now: Date) async throws -> [PlannerRecord] {
        guard !ids.isEmpty else { return [] }
        guard authorized(kind) else { throw PlannerFailure.access }
        let rows = try await PlannerQuery().records(kind, window: PlannerWindow(ids: ids, now: now))
        try Task.checkCancellation()
        guard authorized(kind) else { throw PlannerFailure.access }
        return rows
    }
}
