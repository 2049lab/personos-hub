import Foundation

/// Exercise the profile-to-parser contract without account access or real exports.
@main enum ExportProfilesCheck {
    struct Profile: Decodable {
        struct Runtime: Decodable {
            let type: String
            let extensions: [String]
        }
        let runtime: Runtime
        let permissions: [String]
        let collection: [String]
    }

    static func main() throws {
        let fm = FileManager.default
        let packages = URL(fileURLWithPath: CommandLine.arguments[1])
        let root = fm.temporaryDirectory.resolvingSymlinksInPath().appendingPathComponent(UUID().uuidString)
        try fm.createDirectory(at: root, withIntermediateDirectories: true)
        defer { try? fm.removeItem(at: root) }
        let email = "From: sample@example.invalid\nSubject: Garden\nMessage-ID: <1@example.invalid>\n\nPlant mint.\n"
        let card = "BEGIN:VCARD\nVERSION:3.0\nFN:Mint Sample\nNOTE:omitted\nEND:VCARD\n"
        let examples: [(String, ImportFormat, [String: String])] = [
            ("task-feed", .taskFeed, ["posfeed": """
                [{"source":"garden","account":"sample","id":"plant-1","title":"Plant",
                  "text":"Mint","timestamp":"2024-01-02T10:00:00Z"}]
                """]),
            ("mail-exports", .mail, ["eml": email, "mbox": "From sample@example.invalid Tue Jan  2 12:00:00 2024\n" + email]),
            ("contact-exports", .contacts, ["vcf": card, "vcard": card]),
            ("calendar-exports", .calendar, ["ics": """
                BEGIN:VCALENDAR
                BEGIN:VEVENT
                UID:plant@example.invalid
                DTSTART:20240102T100000Z
                SUMMARY:Plant mint
                BEGIN:VALARM
                DESCRIPTION:omitted
                END:VALARM
                END:VEVENT
                END:VCALENDAR
                """]),
            ("note-exports", .notes, ["md": "# Mint", "markdown": "# Mint", "enex": """
                <en-export><note><title>Plant</title><content><![CDATA[<en-note>Mint</en-note>]]></content>
                <resource><data>omitted</data></resource></note></en-export>
                """]),
            ("transcript-exports", .transcript, ["vtt": "WEBVTT\n\nNOTE omitted\n\n00:01.000 --> 00:02.000\nMint\n",
                                         "srt": "1\n00:00:01,000 --> 00:00:02,000\nMint\n"]),
            ("table-exports", .table, ["csv": "Title,Date\n\"Mint, basil\",2024-01-02\n", "tsv": "Title\tDate\nMint\t2024-01-02\n"])
        ]
        for (id, format, files) in examples {
            let url = packages.appendingPathComponent("\(id)/connector.json")
            let profile = try JSONDecoder().decode(Profile.self, from: Data(contentsOf: url))
            precondition(profile.runtime.type == "file-profile-v1" && profile.collection == ["scheduled"])
            precondition(profile.permissions == ["selected-files"] && Set(profile.runtime.extensions) == Set(files.keys))
            for ext in profile.runtime.extensions {
                let file = root.appendingPathComponent("sample.\(ext)")
                try Data(files[ext]!.utf8).write(to: file)
                let first = try format.parse(file)
                let replay = try format.parse(file)
                precondition(first.count == 1 && first[0].text.localizedCaseInsensitiveContains("mint"))
                precondition(!first[0].text.contains("omitted") && first.map(\.identifier) == replay.map(\.identifier))
                try fm.removeItem(at: file)
                precondition((try? format.parse(file)) == nil)
            }
        }
        print("PASS seven file profiles, thirteen extensions, replay and missing input")
    }
}
