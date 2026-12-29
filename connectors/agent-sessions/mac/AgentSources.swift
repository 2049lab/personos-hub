import Foundation

enum LocalAgent: String, CaseIterable, Identifiable, Sendable, Codable {
  case claude, codex, dsh, hermes, openclaw, opencode, gemini, kimi
  var id: String { rawValue }
  var name: String {
    switch self {
    case .claude: "Claude Code"
    case .codex: "Codex"
    case .dsh: "DeepSeek Harness"
    case .hermes: "Hermes"
    case .openclaw: "OpenClaw"
    case .opencode: "OpenCode"
    case .gemini: "Gemini CLI"
    case .kimi: "Kimi CLI"
    }
  }
  var usesDatabase: Bool { self == .hermes || self == .opencode }
  var hasPlugin: Bool { self == .codex || self == .claude }
  var key: String { "sync:" + rawValue }
  var directory: String {
    switch self {
    case .claude: ".claude/projects"
    case .codex: ".codex/sessions"
    case .dsh: ".dsh/sessions"
    case .hermes: ".hermes/state.db"
    case .openclaw: ".openclaw/agents"
    case .opencode: ".local/share/opencode/opencode.db"
    case .gemini: ".gemini/tmp"
    case .kimi: ".kimi/sessions"
    }
  }
  var directories: [String] {
    self == .kimi ? [directory, ".kimi-code/sessions"] : [directory]
  }

  // Match the upstream wire ID without opening the transcript or any companion files.
  static func kimiSessionID(_ url: URL) -> String? {
    let parts = url.pathComponents
    guard parts.last == "wire.jsonl" else { return nil }
    let nested = parts.dropLast(1).suffix(2).elementsEqual(["agents", "main"])
    let path = parts.dropLast(nested ? 3 : 1)
    guard path.count >= 4, path[path.count - 3] == "sessions",
      [".kimi", ".kimi-code"].contains(path[path.count - 4])
    else { return nil }
    let workspace = path[path.count - 2], session = path[path.count - 1]
    guard [workspace, session].allSatisfy({ value in
      !value.isEmpty && value.allSatisfy { $0.isASCII && ($0.isLetter || $0.isNumber || $0 == "-" || $0 == "_") }
    }) else { return nil }
    return nested ? "\(workspace):main:\(session)" : "\(workspace):\(session)"
  }
  struct Discovery: Sendable {
    var present = false
    var files = [AgentFile]()
    var unreadable = false
  }
  // Only inspect known paths and filesystem metadata before selection.
  func discover(home: URL, includingArchived: Bool = false) -> Discovery {
    var roots = directories
    if includingArchived && self == .codex { roots.append(".codex/archived_sessions") }
    var result = Discovery()
    for path in roots {
      let root = inspect(home.appendingPathComponent(path))
      result.present = result.present || root.present
      result.unreadable = result.unreadable || root.unreadable
      result.files.append(contentsOf: root.files)
    }
    result.files.sort { $0.changed > $1.changed }
    return result
  }
  private func inspect(_ root: URL) -> Discovery {
    let fm = FileManager.default
    let parent = root.deletingLastPathComponent()
    guard fm.fileExists(atPath: parent.path) else { return Discovery() }
    guard parent.resolvingSymlinksInPath().path == parent.path else { return Discovery(unreadable: true) }
    var found = Discovery(present: true)
    guard fm.fileExists(atPath: root.path) else { return found }
    guard root.resolvingSymlinksInPath().path == root.path, fm.isReadableFile(atPath: root.path)
    else {
      found.unreadable = true
      return found
    }
    if usesDatabase {
      if let file = AgentFile(root) { found.files = [file] }
      else { found.unreadable = true }
      return found
    }
    guard
      let items = fm.enumerator(
        at: root, includingPropertiesForKeys: AgentFile.keys,
        options: [.skipsHiddenFiles, .skipsPackageDescendants],
        errorHandler: { _, _ in
          found.unreadable = true
          return true
        })
    else {
      found.unreadable = true
      return found
    }
    for case let url as URL in items {
      if Task.isCancelled { break }
      let name = url.lastPathComponent
      if ["subagents", "tool-results", "node_modules", "plugins"].contains(name) {
        items.skipDescendants()
        continue
      }
      if url.hasDirectoryPath && (self == .gemini || self == .kimi) {
        // Do not descend into unrelated project files or subagent workspaces.
        let allowed = self == .gemini
          ? items.level == 1 || (items.level == 2 && name == "chats")
          : items.level <= 2 || (items.level == 3 && name == "agents") || (items.level == 4 && name == "main")
        if !allowed { items.skipDescendants() }
        continue
      }
      guard
        !["settings", "history", "auth", "credentials", "session_index"].contains(
          name.components(separatedBy: ".").first ?? "")
      else { continue }
      switch self {
      case .claude: guard name.hasSuffix(".jsonl"), !name.hasPrefix("agent-") else { continue }
      case .codex:
        guard name.hasPrefix("rollout-"), name.hasSuffix(".jsonl") || name.hasSuffix(".jsonl.zst")
        else { continue }
      case .dsh: guard name.hasSuffix(".jsonl") || name.hasSuffix(".jsonl.zstd") else { continue }
      case .openclaw:
        guard name.hasSuffix(".jsonl"),
          url.deletingLastPathComponent().lastPathComponent == "sessions"
        else { continue }
      case .gemini:
        guard items.level == 3, url.deletingLastPathComponent().lastPathComponent == "chats",
          name.hasPrefix("session-"),
          name.hasSuffix(".json") || name.hasSuffix(".jsonl")
        else { continue }
      case .kimi:
        guard (items.level == 3 || items.level == 5), Self.kimiSessionID(url) != nil else { continue }
      case .hermes, .opencode: continue
      }
      if let file = AgentFile(url) { found.files.append(file) }
    }
    return found
  }
}

struct AgentFile: Sendable {
  static let keys: [URLResourceKey] = [
    .isRegularFileKey, .isSymbolicLinkKey, .fileSizeKey, .contentModificationDateKey,
  ]
  let url: URL
  let changed: Date
  let stamp: String
  var key: String { Library.hash(url.path) }

  init?(_ file: URL) {
    guard let info = try? file.resourceValues(forKeys: Set(Self.keys)), info.isRegularFile == true,
      info.isSymbolicLink != true, let modified = info.contentModificationDate
    else { return nil }
    // DirectoryEnumerator expands /var to /private/var on macOS, whereas
    // Foundation's canonical path omits /private. Only normalize that alias.
    if file.path.hasPrefix("/private/"), "/private" + file.resolvingSymlinksInPath().path == file.path {
      url = file.resolvingSymlinksInPath()
    } else { url = file }
    changed = modified
    var value = "\(info.fileSize ?? 0)/\(modified.timeIntervalSince1970)"
    if file.pathExtension == "db" {
      var main = Darwin.stat()
      guard lstat(file.path, &main) == 0, main.st_mode & S_IFMT == S_IFREG, main.st_nlink == 1 else { return nil }
      value += "/\(main.st_dev)/\(main.st_ino)"
      for suffix in ["-wal", "-shm", "-journal"] {
        let side = URL(fileURLWithPath: file.path + suffix)
        var stat = Darwin.stat()
        if lstat(side.path, &stat) != 0 {
          guard errno == ENOENT else { return nil }
          continue
        }
        guard stat.st_mode & S_IFMT == S_IFREG, stat.st_nlink == 1 else { return nil }
        if suffix == "-wal" {
          value += "/\(stat.st_size)/\(stat.st_mtimespec.tv_sec).\(stat.st_mtimespec.tv_nsec)"
        }
      }
    }
    stamp = value
  }

  func captures(from agent: LocalAgent, selecting sessionID: String? = nil, preview: Bool = false) throws -> [Capture] {
    guard url.resolvingSymlinksInPath().path == url.path else { throw LocalFailure("来源路径已变更") }
    if !agent.usesDatabase {
      let capture = try SessionText.readLog(url, from: agent, preview: preview)
      return capture.map { [$0] } ?? []
    }
    guard url.path.hasSuffix("/" + agent.directory), AgentFile(url) != nil else {
      throw LocalFailure("会话数据库路径已变更")
    }
    let db = try SQL.sessionDatabase(url)
    if agent == .opencode {
      return try OpenCodeSessions(db).captures(selecting: sessionID)
    }
    let selected = sessionID.map { [$0] } ?? []
    let sessions = try db.run("SELECT id,started_at FROM sessions WHERE parent_session_id IS NULL"
                              + (sessionID == nil ? "" : " AND id=?"), selected)
    guard !sessions.isEmpty else { return [] }
    let fields = Set(try db.run("PRAGMA table_info(sessions)").map { $0["name"] })
    if fields.isSuperset(of: ["source", "model", "ended_at", "message_count"]),
       let rows = try AgentsView.read(url, from: .hermes, selecting: sessionID) {
      let roots = Set(sessions.map { $0["id"] })
      return rows.filter { roots.contains($0.id) }.compactMap { SessionText.normalized($0, from: .hermes) }
    }
    let messages = try db.run(
      """
      SELECT m.session_id, m.role, m.content, m.timestamp FROM messages m JOIN sessions s ON m.session_id=s.id
      WHERE s.parent_session_id IS NULL AND m.role IN ('user','assistant')
      """ + (sessionID == nil ? "" : " AND m.session_id=?") + " ORDER BY m.session_id,m.timestamp,m.id", selected)
    let groups = Dictionary(grouping: messages) { $0["session_id"] }
    return try sessions.compactMap { row in
      try Task.checkCancellation()
      return SessionText.hermes(
        groups[row["id"]] ?? [], id: row["id"],
        date: SourceTime.parse(row["started_at"]))
    }
  }
}

enum AgentLog {
  static func decoder(_ input: FileHandle) throws -> (process: Process, output: FileHandle) {
    guard let executable = ["/opt/homebrew/bin/zstd", "/usr/local/bin/zstd"].first(
      where: FileManager.default.isExecutableFile(atPath:))
    else { throw LocalFailure("读取压缩记录需要 zstd") }
    let process = Process()
    let pipe = Pipe()
    process.executableURL = URL(fileURLWithPath: executable)
    process.arguments = ["-qdc"]
    process.standardInput = input
    process.standardOutput = pipe
    process.standardError = FileHandle.nullDevice
    try process.run()
    return (process, pipe.fileHandleForReading)
  }

  // Limit memory even if one log line includes a large encoded image.
  static func read(_ file: URL, chunkSize: Int = 256 * 1024, line: (Data) throws -> Void) throws {
    let input = try FileHandle(forReadingFrom: file)
    defer { try? input.close() }
    let compressed = ["zst", "zstd"].contains(file.pathExtension)
    let decoder = compressed ? try Self.decoder(input) : nil
    let reader = decoder?.output ?? input
    defer {
      if let decoder {
        try? reader.close()
        if decoder.process.isRunning { decoder.process.terminate() }
      }
    }
    var pending = Data()
    while let chunk = try reader.read(upToCount: chunkSize), !chunk.isEmpty {
      try Task.checkCancellation()
      var rest = chunk[...]
      while let end = rest.firstIndex(of: 10) {
        pending.append(rest[..<end])
        if !pending.isEmpty { try autoreleasepool { try line(pending) } }
        pending.removeAll(keepingCapacity: true)
        rest = rest[rest.index(after: end)...]
      }
      pending.append(rest)
      if pending.count > 32 * 1024 * 1024 { throw LocalFailure("单条日志过大，请检查原件") }
    }
    if let process = decoder?.process {
      process.waitUntilExit()
      guard process.terminationStatus == 0 else { throw LocalFailure("压缩记录暂时无法读取") }
    }
    if !pending.isEmpty { try line(pending) }
  }
}
