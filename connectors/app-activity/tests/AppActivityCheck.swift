import AppKit

/// Synthetic clock and applications only. The lifecycle test denies all console access.
@main enum AppActivityCheck {
    static let editor = AppActivityCounter.App(bundleID: "org.example.Editor", name: "Editor")!
    static let music = AppActivityCounter.App(bundleID: "org.example.Music", name: "Music")!
    static let utc = TimeZone(secondsFromGMT: 0)!
    static let base = Date(timeIntervalSince1970: 1_704_067_200) // 2024-01-01 00:00 UTC

    static func row(_ app: AppActivityCounter.App, seconds: Int, day: String = "2024-01-01") -> AppActivityUsage {
        AppActivityUsage(day: day, bundleID: app.bundleID, name: app.name, seconds: seconds)
    }

    struct Fixture {
        var counter = AppActivityCounter()
        var start = base
        var zone = utc

        mutating func visit(_ app: AppActivityCounter.App?, _ time: Double, idle: Double = 0) {
            counter.sample(app, at: start.addingTimeInterval(time), uptime: time, idle: idle, zone: zone)
        }
    }

    static func totals() {
        var f = Fixture()
        f.visit(editor, 0)
        f.visit(music, 2.5)
        f.visit(editor, 6.5)
        f.visit(editor, 6.5)
        precondition(f.counter.drain() == [row(editor, seconds: 2), row(music, seconds: 4)])
        precondition(f.counter.drain().isEmpty)
        f.visit(nil, 8)
        f.visit(editor, 14)
        f.visit(editor, 16)
        precondition(f.counter.drain() == [row(editor, seconds: 4)])
        f.counter.pause()
        f.visit(editor, 26)
        precondition(f.counter.drain().isEmpty)
    }

    static func privacy() {
        precondition(AppActivityCounter.App(bundleID: nil, name: "Unknown") == nil)
        precondition(AppActivityCounter.App(bundleID: "bad/id", name: "Bad") == nil)
        precondition(AppActivityCounter.App(bundleID: editor.bundleID, name: nil)?.name == editor.bundleID)
        var f = Fixture()
        f.visit(music, 0)
        f.visit(editor, 3)
        f.visit(editor, 7)
        f.counter.exclude([editor.bundleID.lowercased()])
        f.visit(editor, 10)
        f.visit(music, 15)
        f.visit(editor, 16)
        precondition(f.counter.drain() == [row(music, seconds: 4)])
        f.counter.exclude([])
        f.visit(editor, 20)
        f.visit(editor, 21)
        precondition(f.counter.drain() == [row(editor, seconds: 1)])
    }

    static func interruptions() {
        var f = Fixture()
        f.visit(editor, 0, idle: 297)
        f.visit(editor, 10, idle: 307)
        f.visit(editor, 14)
        f.visit(editor, 16)
        precondition(f.counter.drain() == [row(editor, seconds: 5)])
        f.visit(editor, 26, idle: .infinity)
        f.visit(editor, 36, idle: .nan)
        f.visit(editor, 46, idle: -1)
        f.visit(editor, 56)
        f.visit(editor, 100)
        f.visit(editor, 99)
        f.start.addTimeInterval(3_600)
        f.visit(editor, 100)
        precondition(f.counter.drain().isEmpty)
        f.visit(editor, 101)
        precondition(f.counter.drain() == [row(editor, seconds: 1)])
        var gate = AppActivityVisibility()
        for (pause, _) in AppActivityVisibility.workspaceEvents + AppActivityVisibility.screenEvents {
            gate.receive(pause)
            gate.receive(pause)
            precondition(!gate.visible)
        }
        let events = AppActivityVisibility.screenEvents + AppActivityVisibility.workspaceEvents
        for (_, resume) in events {
            precondition(!gate.visible)
            gate.receive(resume)
        }
        precondition(gate.visible)
    }

    static func localDays() {
        var f = Fixture(zone: TimeZone(secondsFromGMT: -8 * 3600)!)
        f.visit(editor, 28_798)
        f.visit(editor, 28_803)
        precondition(f.counter.drain() == [
            row(editor, seconds: 2, day: "2023-12-31"), row(editor, seconds: 3)
        ])
        f.zone = utc
        f.visit(editor, 28_813)
        precondition(f.counter.drain().isEmpty)
    }

    @MainActor static func main() {
        totals()
        privacy()
        interruptions()
        localDays()
        var checks = 0
        let monitor = AppActivityMonitor(consoleUnlocked: {
            checks += 1
            return false
        }) { _ in preconditionFailure("Usage delivered while denied") }
        monitor.flush()
        monitor.setExcludedBundleIDs([editor.bundleID])
        monitor.stop()
        precondition(checks == 0)
        monitor.start()
        monitor.start()
        precondition(checks == 1)
        monitor.stop()
        let stopped = checks
        monitor.flush()
        monitor.stop()
        precondition(checks == stopped)
        print("PASS app activity deltas, local midnight, idle, privacy, sleep and lock")
    }
}
