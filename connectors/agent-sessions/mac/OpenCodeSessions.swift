import Foundation

/// Read only the dialogue projection. The full OpenCode parser also decodes
/// attachments, commands and tool outputs that the session archive must omit.
struct OpenCodeSessions {
    private let db: SQL
    private let roots: String
    private let legacy: Bool
    private let projected: Bool
    private let sequenced: Bool

    init(_ db: SQL) throws {
        self.db = db
        // One snapshot covers both the ownership check and the selected messages.
        try db.run("BEGIN")
        let names = Set(try db.run("SELECT name FROM sqlite_master WHERE type='table'").map { $0["name"] })
        legacy = names.isSuperset(of: ["message", "part"])
        projected = names.contains("session_message")
        sequenced = try db.run("PRAGMA table_info(session_message)").contains { $0["name"] == "seq" }
        var branches: [String] = []
        for table in ["session_v2", "session"] where names.contains(table) {
            let columns = Set(try db.run("PRAGMA table_info(\(table))").map { $0["name"] })
            let title = columns.contains("title") ? "s.title" : "''"
            let path = columns.contains("directory") ? "coalesce(s.directory,'')" : "''"
            var query = """
                SELECT s.id, \(title) AS title, s.time_created FROM \(table) s
                WHERE s.parent_id IS NULL AND length(s.id)>0 AND instr(s.id,char(0))=0
                  AND \(path)<>?1 AND instr(\(path),?1||'/')=0
                """
            if table == "session" {
                // Backups remain after a v2 migration. Never resurrect a deleted
                // session or fall back from a v2 child to an older root record.
                if names.contains("session_v2") {
                    query += " AND NOT EXISTS(SELECT 1 FROM session_v2 v WHERE v.id=s.id)"
                }
                if names.contains("kv") {
                    query += """
                         AND NOT EXISTS(SELECT 1 FROM kv WHERE key='migration.v1-v2'
                         AND (json_extract(value,'$.phase')='completed'
                         OR (json_extract(value,'$.phase')='sessions' AND s.id>=json_extract(value,'$.cursor'))))
                        """
                }
            }
            branches.append(query)
        }
        guard !branches.isEmpty, legacy || projected else { throw LocalFailure("暂不支持此 OpenCode 会话格式。") }
        roots = branches.joined(separator: " UNION ALL ")
    }

    private func rows(_ query: String, selecting ids: [String]? = nil) throws -> [DBRow] {
        try Task.checkCancellation()
        if ids?.isEmpty == true { return [] }
        let filter = ids.map { " WHERE id IN (" + Array(repeating: "?", count: $0.count).joined(separator: ",") + ")" } ?? ""
        let sql = "WITH roots AS (SELECT * FROM (\(roots))\(filter)) " + query
        let args = [Library.support.appendingPathComponent("Pico").path] + (ids ?? [])
        return try db.run(sql, args)
    }

    func ids() throws -> [String] {
        try rows("SELECT id AS session_id FROM roots ORDER BY time_created DESC,id").map { $0["session_id"] }
    }

    // Never return message text to discovery or title-only browsing.
    func index(file: URL) throws -> [LocalSession] {
        let times = try dialogue(metadataOnly: true, selecting: nil)
        return try rows("SELECT id AS session_id,title,time_created FROM roots").map { row in
            let id = row["session_id"]
            return LocalSession(agent: .opencode, file: file, id: id, title: row["title"],
                                started: SourceTime.parse(row["time_created"]), origin: "会话创建",
                                userTimes: times[id]?.compactMap { SourceTime.parse($0["created"])?.timeIntervalSince1970 } ?? [])
        }
    }

    func captures(selecting id: String?) throws -> [Capture] {
        try page(selecting: id.map { [$0] }, previous: nil).compactMap(\.capture)
    }

    struct Entry: Sendable {
        let key: String
        let digest: String
        let capture: Capture?
    }

    /// Limit both the root lookup and JSON expansion to this page. Never hash tool or reasoning fields.
    func page(selecting ids: [String]?, previous: [String: String]?) throws -> [Entry] {
        let sessions = try rows("SELECT id AS session_id,title,time_created FROM roots", selecting: ids)
        guard !sessions.isEmpty else { return [] }
        let messages = try dialogue(metadataOnly: false, selecting: ids)
        return try sessions.map { row in
            try Task.checkCancellation()
            let id = row["session_id"]
            let key = Library.hash(id)
            let parts = messages[id] ?? []
            var digest = ""
            if let previous {
                let signatures = parts.map { [$0["role"], $0["created"], Library.hash($0["body"])] }
                digest = Library.hash(([row["time_created"], Library.hash(row["title"])] + signatures.flatMap { $0 })
                    .joined(separator: "/"))
                if previous[key] == digest { return Entry(key: key, digest: digest, capture: nil) }
            }
            let turns = parts.map {
                SessionTurn(role: $0["role"], text: $0["body"], at: SourceTime.parse($0["created"])?.timeIntervalSince1970)
            }
            let conversation = AgentsView.Conversation(id: id, title: row["title"],
                started: SourceTime.parse(row["time_created"])?.timeIntervalSince1970, turns: turns)
            return Entry(key: key, digest: digest, capture: SessionText.normalized(conversation, from: .opencode))
        }
    }

    private func dialogue(metadataOnly: Bool, selecting ids: [String]?) throws -> [String: [DBRow]] {
        var queries: [String] = []
        if legacy {
            let body = metadataOnly ? "''" : "json_extract(p.data,'$.text')"
            var query = """
                SELECT m.session_id,m.id,m.time_created AS created,json_extract(m.data,'$.role') AS role,
                       \(body) AS body,NULL AS seq,p.time_created AS pos,p.id AS tie
                FROM roots r JOIN message m ON m.session_id=r.id JOIN part p ON p.message_id=m.id AND p.session_id=r.id
                WHERE json_extract(m.data,'$.role') IN ('user','assistant')
                  AND json_extract(m.data,'$.summary') IS NOT 1
                  AND coalesce(json_extract(m.data,'$.synthetic'),0)=0 AND coalesce(json_extract(m.data,'$.ignored'),0)=0
                  AND json_extract(m.data,'$.mode') IS NOT 'compaction'
                  AND json_extract(p.data,'$.type')='text' AND json_type(p.data,'$.text')='text'
                  AND coalesce(json_extract(p.data,'$.synthetic'),0)=0 AND coalesce(json_extract(p.data,'$.ignored'),0)=0
                """
            if projected {
                query += " AND NOT EXISTS(SELECT 1 FROM session_message v WHERE v.id=m.id AND v.session_id=m.session_id)"
            }
            queries.append(query)
        }
        if projected {
            let seq = sequenced ? "m.seq" : "NULL"
            let body = metadataOnly ? "''" : "json_extract(m.data,'$.text')"
            let source = """
                FROM roots r JOIN session_message m ON m.session_id=r.id
                """
            queries.append("""
                SELECT m.session_id,m.id,m.time_created AS created,m.type AS role,\(body) AS body,\(seq) AS seq,0 AS pos,'' AS tie
                \(source) WHERE m.type='user' AND json_type(m.data,'$.text')='text'
                  AND coalesce(json_extract(m.data,'$.synthetic'),0)=0 AND coalesce(json_extract(m.data,'$.ignored'),0)=0
                """)
            if !metadataOnly {
                queries.append("""
                    SELECT m.session_id,m.id,m.time_created AS created,m.type AS role,json_extract(p.value,'$.text') AS body,
                           \(seq) AS seq,p.key AS pos,'' AS tie
                    \(source) JOIN json_each(m.data,'$.content') p
                    WHERE m.type='assistant' AND coalesce(json_extract(m.data,'$.synthetic'),0)=0
                      AND coalesce(json_extract(m.data,'$.ignored'),0)=0 AND p.type='object' AND json_extract(p.value,'$.type')='text'
                      AND json_type(p.value,'$.text')='text' AND coalesce(json_extract(p.value,'$.synthetic'),0)=0
                      AND coalesce(json_extract(p.value,'$.ignored'),0)=0
                    """)
            }
        }
        let parts = queries.joined(separator: " UNION ALL ")
        // A partially migrated thread can contain unmatched v1 messages.
        // Merge those by creation time instead of pushing NULL sequences first.
        let sql = metadataOnly
            ? "SELECT DISTINCT session_id,id,created FROM (\(parts)) WHERE role='user' ORDER BY created,id"
            : """
                SELECT session_id,role,created,group_concat(body,char(10) ORDER BY pos,tie) AS body
                FROM (\(parts)) GROUP BY session_id,id
                ORDER BY session_id,
                  CASE WHEN count(seq) OVER (PARTITION BY session_id) = count(*) OVER (PARTITION BY session_id)
                       THEN seq ELSE created END, created,id
                """
        return Dictionary(grouping: try rows(sql, selecting: ids)) { $0["session_id"] }
    }
}
