import Foundation

/// Only synthetic dates and projected values. No EventKit store or authorization prompt.
@main enum PlannerCheck {
    static func date(_ text: String) -> Date {
        ISO8601DateFormatter().date(from: text)!
    }

    @MainActor static func main() async throws {
        let labels = PlannerCalendar.distinguish([
            (id: "a", title: "Team", account: "Work"), (id: "b", title: "Team", account: "Home"),
            (id: "c", title: "Errands", account: "Home"), (id: "d", title: "Team", account: "Work")
        ])
        precondition(Set(labels.map(\.name)) == ["Team · Home", "Team · Work (1)", "Team · Work (2)", "Errands"])
        let now = date("2026-03-09T10:00:00Z")
        let window = try PlannerWindow(ids: ["sample", "other"], now: now, zone: TimeZone(identifier: "America/Los_Angeles")!)
        precondition(window.start == date("2026-03-02T08:00:00Z"))
        precondition(window.end == date("2026-03-24T07:00:00Z"))
        let empty = try await PlannerReader().read(.events, ids: [], now: now)
        precondition(empty.isEmpty)

        func event(_ list: String, _ start: Date, _ end: Date, _ title: String = "Walk",
                   original: Date? = nil, day: Bool = false) -> PlannerRecord? {
            window.event(list: list, item: "series", title: title, from: start, to: end,
                         allDay: day, occurrence: original)
        }

        let before = window.start.addingTimeInterval(-10)
        let after = window.end.addingTimeInterval(10)
        precondition(event("ignored", now, now) == nil)
        precondition(event("sample", before, window.start) == nil)
        precondition(event("sample", window.end, after) == nil)
        precondition(event("sample", before, now) != nil)
        precondition(event("sample", now, after) != nil)
        precondition(event("sample", now, before) == nil)
        let initial = event("sample", now, now)!
        let later = now.addingTimeInterval(3600)
        let changed = event("sample", later, later, "  New\n  name ")!
        precondition(initial.id == changed.id && changed.title == "New name")
        precondition(initial.id != event("other", now, now)?.id)
        let first = event("sample", now, later, original: now)!
        let moved = event("sample", later, later, original: now)!
        let second = event("sample", later, later, original: later)!
        precondition(first.id == moved.id && second.id != first.id)
        precondition(window.closest([initial, changed]) == [changed])

        let sunday = date("2026-03-08T08:00:00Z")
        let monday = date("2026-03-09T07:00:00Z")
        let allDay = event("sample", sunday, monday, day: true)!
        precondition(allDay.text == "2026-03-08 全天")
        let days = event("sample", window.start, monday, day: true)!
        precondition(days.text == "2026-03-02 全天 — 2026-03-08 全天")
        precondition(initial.text.contains("2026-03-09 03:00"))

        func reminder(_ due: DateComponents?, finished: Date? = nil,
                      list: String = "sample") -> PlannerRecord? {
            window.reminder(list: list, item: "task", title: "Read", due: due,
                            completed: finished != nil, finished: finished)
        }
        let floating = DateComponents(year: 2026, month: 3, day: 9)
        let due = reminder(floating)!
        precondition(due.text.contains("全天") && due.occurred == monday)
        precondition(reminder(nil) == nil)
        precondition(reminder(DateComponents(day: 9)) == nil)
        precondition(reminder(DateComponents(year: 2026, month: 2, day: 31)) == nil)
        precondition(reminder(DateComponents(year: 2026, month: 3, day: 24)) == nil)
        precondition(reminder(floating, list: "ignored") == nil)
        precondition(reminder(nil, finished: before) == nil)
        precondition(reminder(nil, finished: later) == nil)
        let complete = reminder(nil, finished: now)!
        precondition(complete.id == due.id && complete.text.contains("已完成") && complete.occurred == now)
        let inUTC = DateComponents(timeZone: TimeZone(secondsFromGMT: 0), year: 2026, month: 3, day: 9, hour: 10)
        precondition(reminder(inUTC)?.occurred == now)
        let many = (0..<510).map {
            PlannerRecord(id: String($0), title: "Task", occurred: now.addingTimeInterval(Double($0)), text: "")
        }
        precondition(window.closest(many.reversed()) == Array(many.prefix(500)))
        print("PASS selected calendars, local dates, daylight saving, recurrence, reminder edits and cap")
    }
}
