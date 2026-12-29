import AppKit

/// Deltas only. The host merges them into the local day's totals.
struct AppActivityUsage: Equatable, Sendable {
    let day: String
    let bundleID: String
    let name: String
    let seconds: Int
}

/// No event log. Keep one observation and a running duration per app and local day.
struct AppActivityCounter {
    struct App: Equatable {
        let bundleID: String
        let name: String

        init?(bundleID: String?, name: String?) {
            guard let id = bundleID, !id.isEmpty, id.utf8.count <= 255,
                  id.utf8.allSatisfy({ (48...57).contains($0) || (65...90).contains($0)
                    || (97...122).contains($0) || $0 == 45 || $0 == 46 || $0 == 95 }) else { return nil }
            self.bundleID = id
            let label = name?.components(separatedBy: .controlCharacters).joined(separator: " ")
                .trimmingCharacters(in: .whitespacesAndNewlines) ?? ""
            self.name = label.isEmpty ? id : String(label.prefix(128))
        }
    }

    private struct Reading {
        let app: App
        let time: Date
        let uptime: TimeInterval
        let idle: TimeInterval
        let zone: TimeZone
    }

    private struct Key: Hashable {
        let day: String
        let id: String
    }

    private var previous: Reading?
    private var pending = [Key: (name: String, duration: TimeInterval)]()
    private var excluded = Set<String>()
    static let idleLimit: TimeInterval = 300

    mutating func exclude(_ bundleIDs: Set<String>) {
        excluded = Set(bundleIDs.map { $0.lowercased() })
        if let previous, excluded.contains(previous.app.bundleID.lowercased()) { pause() }
        pending = pending.filter { !excluded.contains($0.key.id.lowercased()) }
    }

    mutating func pause() { previous = nil }

    mutating func sample(_ app: App?, at now: Date, uptime: TimeInterval, idle: TimeInterval,
                         zone: TimeZone = .current) {
        guard idle.isFinite, idle >= 0, uptime.isFinite, uptime >= 0, now.timeIntervalSince1970.isFinite else {
            pause()
            return
        }
        let last = previous
        if let app, !excluded.contains(app.bundleID.lowercased()), idle < Self.idleLimit {
            previous = Reading(app: app, time: now, uptime: uptime, idle: idle, zone: zone)
        } else {
            pause()
        }
        guard let last, last.zone == zone else { return }
        let elapsed = uptime - last.uptime
        // Drop discontinuities, missed wake notifications and long stalls instead of guessing.
        guard elapsed > 0, elapsed <= 30, abs(now.timeIntervalSince(last.time) - elapsed) < 2 else { return }

        // A switch ends the previous app's interval. A new input after the idle deadline
        // cannot turn the intervening idle seconds back into foreground time.
        let seconds = min(elapsed, Self.idleLimit - last.idle)
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = zone
        guard let midnight = calendar.dateInterval(of: .day, for: last.time)?.end else { return }
        let before = min(seconds, midnight.timeIntervalSince(last.time))
        add(last.app, seconds: before, date: last.time, calendar: calendar)
        add(last.app, seconds: seconds - before, date: midnight, calendar: calendar)
    }

    private mutating func add(_ app: App, seconds: TimeInterval, date: Date, calendar: Calendar) {
        guard seconds > 0 else { return }
        let parts = calendar.dateComponents([.year, .month, .day], from: date)
        guard let year = parts.year, let month = parts.month, let day = parts.day else { return }
        let key = Key(day: String(format: "%04d-%02d-%02d", year, month, day), id: app.bundleID)
        pending[key, default: (app.name, 0)].duration += seconds
    }

    mutating func drain() -> [AppActivityUsage] {
        var rows = [AppActivityUsage]()
        let latestDay = pending.keys.map(\.day).max()
        for (key, value) in pending {
            let whole = Int(value.duration)
            if whole > 0 {
                rows.append(AppActivityUsage(day: key.day, bundleID: key.id, name: value.name, seconds: whole))
            }
            // Carry fractions across switches and flushes, without retaining prior days.
            let remainder = value.duration - Double(whole)
            pending[key] = remainder > 0 && key.day == latestDay ? (value.name, remainder) : nil
        }
        return rows.sorted { ($0.day, $0.bundleID) < ($1.day, $1.bundleID) }
    }
}

/// A display wake can precede screen unlock and a second user's login can overlap sleep.
struct AppActivityVisibility {
    private var suspended = Set<Notification.Name>()

    static let workspaceEvents = [
        (NSWorkspace.willSleepNotification, NSWorkspace.didWakeNotification),
        (NSWorkspace.screensDidSleepNotification, NSWorkspace.screensDidWakeNotification),
        (NSWorkspace.sessionDidResignActiveNotification, NSWorkspace.sessionDidBecomeActiveNotification),
    ]
    static let screenEvents: [(Notification.Name, Notification.Name)] = [
        (.init("com.apple.screenIsLocked"), .init("com.apple.screenIsUnlocked")),
        (.init("com.apple.screensaver.didstart"), .init("com.apple.screensaver.didstop")),
    ]

    var visible: Bool { suspended.isEmpty }

    mutating func receive(_ event: Notification.Name) {
        for (pause, resume) in Self.workspaceEvents + Self.screenEvents {
            if event == pause { suspended.insert(pause) }
            if event == resume { suspended.remove(pause) }
        }
    }
}

/// The host controls consent and verifies that the current user's console is unlocked.
/// Only an explicit start registers observers or asks macOS for the foreground app.
@MainActor final class AppActivityMonitor: NSObject {
    private let consoleUnlocked: () -> Bool
    private let onUsage: ([AppActivityUsage]) -> Void
    private var timer: Task<Void, Never>?
    private var counter = AppActivityCounter()
    private var excluded = Set<String>()
    private var visibility = AppActivityVisibility()

    init(consoleUnlocked: @escaping () -> Bool, onUsage: @escaping ([AppActivityUsage]) -> Void) {
        self.consoleUnlocked = consoleUnlocked
        self.onUsage = onUsage
    }

    deinit { timer?.cancel() }

    func setExcludedBundleIDs(_ ids: Set<String>) {
        excluded = ids
        counter.exclude(ids)
        sample()
    }

    func start() {
        guard timer == nil else { return }
        let center = NSWorkspace.shared.notificationCenter
        center.addObserver(self, selector: #selector(changed), name: NSWorkspace.didActivateApplicationNotification,
                           object: nil)
        for pair in AppActivityVisibility.workspaceEvents {
            for event in [pair.0, pair.1] {
                center.addObserver(self, selector: #selector(changed), name: event, object: nil)
            }
        }
        for pair in AppActivityVisibility.screenEvents {
            for event in [pair.0, pair.1] {
                DistributedNotificationCenter.default().addObserver(
                    self, selector: #selector(changed), name: event, object: nil, suspensionBehavior: .deliverImmediately)
            }
        }
        timer = Task { [weak self] in
            var ticks = 0
            while !Task.isCancelled {
                do { try await Task.sleep(for: .seconds(10)) } catch { return }
                guard let self, !Task.isCancelled else { return }
                self.sample()
                ticks += 1
                if ticks == 6 {
                    ticks = 0
                    self.deliver()
                }
            }
        }
        sample()
    }

    func flush() {
        guard timer != nil else { return }
        sample()
        deliver()
    }

    func stop() {
        guard let timer else { return }
        sample()
        timer.cancel()
        self.timer = nil
        NSWorkspace.shared.notificationCenter.removeObserver(self)
        DistributedNotificationCenter.default().removeObserver(self)
        visibility = AppActivityVisibility()
        let rows = counter.drain()
        counter = AppActivityCounter()
        counter.exclude(excluded)
        if !rows.isEmpty { onUsage(rows) }
    }

    @objc private func changed(_ notification: Notification) {
        guard timer != nil else { return }
        visibility.receive(notification.name)
        guard visibility.visible else {
            counter.pause()
            deliver()
            return
        }
        sample()
    }

    private func sample() {
        guard timer != nil, visibility.visible, consoleUnlocked() else { counter.pause(); return }
        // kCGAnyInputEventType is a C macro; only ask for the elapsed idle duration.
        let idle = CGEventSource.secondsSinceLastEventType(.hidSystemState, eventType: CGEventType(rawValue: .max)!)
        let frontmost = (0..<AppActivityCounter.idleLimit).contains(idle) ? NSWorkspace.shared.frontmostApplication : nil
        let app = frontmost.flatMap { app -> AppActivityCounter.App? in
            guard app.activationPolicy == .regular else { return nil }
            return AppActivityCounter.App(bundleID: app.bundleIdentifier, name: app.localizedName)
        }
        counter.sample(app, at: Date(), uptime: ProcessInfo.processInfo.systemUptime, idle: idle)
    }

    private func deliver() {
        let rows = counter.drain()
        if !rows.isEmpty { onUsage(rows) }
    }
}
