"""Synthetic history exports with no network, browser profile, account or media access."""
from datetime import datetime
import json
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import history
import publish


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.input = self.root / "export"
        self.output = self.root / "feed.posfeed"

    def run_adapter(self, source, data, *, ok=True):
        if isinstance(data, list):
            data = json.dumps(data)
        self.input.write_bytes(data.encode() if isinstance(data, str) else data)
        result = subprocess.run([sys.executable, "-IB", history.__file__, source, self.input, self.output,
                                 "--account", "test1"], capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0 if ok else 1, result.stderr)
        self.assertNotIn(b"SECRET", result.stdout + result.stderr)
        self.assertNotIn(str(self.root).encode(), result.stdout + result.stderr)
        if not ok:
            return None
        encoded = self.output.read_bytes()
        self.assertNotIn(b"SECRET", encoded)
        rows, scope = publish.batch(encoded)
        self.assertEqual(scope, (source, "test1"))
        self.assertEqual(self.output.stat().st_mode & 0o777, 0o600)
        return rows

    def test_spotify_utc_tracks_episodes_private_and_skipped(self):
        play = dict(ts="2025-01-01T01:00:00Z", master_metadata_track_name="Morning breeze",
                    master_metadata_album_artist_name="Dawn", spotify_track_uri="spotify:track:abc",
                    ip_addr="SECRET", ms_played=123450, platform="SECRET", username="SECRET")
        episode = dict(ts="2025-01-04T11:30:00+08:00", episode_name="Down to Earth",
                       episode_show_name="Seeds", spotify_episode_uri="spotify:episode:xyz", ms_played=24000)
        first, second = self.run_adapter("spotify", [play, episode, dict(play, incognito_mode=True),
                                                      dict(play, ms_played=0)])
        self.assertEqual(first["title"], "Morning breeze")
        self.assertEqual(first["text"], "Dawn: Morning breeze · 123.45 s")
        self.assertEqual(second["timestamp"], "2025-01-04T03:30:00+00:00")
        self.assertIn("Seeds", second["text"])
        edited, = self.run_adapter("spotify", [dict(play, master_metadata_track_name="New name")])
        self.assertEqual(edited["id"], first["id"])

    def test_youtube_only_watches_and_stripped_urls(self):
        video = dict(title="Watched A field", titleUrl="https://www.youtube.com/watch?v=abcdefghijk&t=SECRET",
                     subtitles=[{"name": "Test channel", "url": "SECRET"}],
                     time="2026-03-12T01:01:03.123Z", locationInfos=["SECRET"])
        skipped = [dict(video, title="SECRET", titleUrl=url) for url in (
            "https://www.youtube.com/results?search_query=SECRET",
            "https://youtube.com.example.invalid/watch?v=abcdefghijk",
            "https://example.invalid@youtube.com/watch?v=abcdefghijk")]
        skipped.append(dict(video, title="SECRET", details=[{"name": "From Google Ads"}]))
        row, short = self.run_adapter("youtube", [video, *skipped, dict(
            video, titleUrl="https://youtube.com/shorts/Q123456789z?tag=SECRET")])
        self.assertEqual(row["text"], "Test channel: https://www.youtube.com/watch?v=abcdefghijk")
        self.assertEqual(row["timestamp"], "2026-03-12T01:01:03+00:00")
        self.assertIn("Q123456789z", short["text"])
        self.assertNotEqual(row["id"], short["id"])
        original = self.output.read_bytes()
        self.run_adapter("youtube", [video, dict(video, time="SECRET")], ok=False)
        self.assertEqual(original, self.output.read_bytes())

    def test_chrome_html_no_scripts_credentials_or_embedded_icons(self):
        html = """<!DOCTYPE NETSCAPE-Bookmark-file-1>
        <TITLE>Bookmarks</TITLE><DL><p>
        <DT><H3 ADD_DATE="1700000000">SECRET</H3>
        <DT><A HREF="https://example.invalid/home?token=SECRET#SECRET"
          ADD_DATE="1700000000" ICON="data:image/png,SECRET">A &amp; B</A>
        <DT><A HREF="javascript:SECRET()" ADD_DATE="1700000000">SECRET</A>
        <DT><A HREF="file:///SECRET" ADD_DATE="1700000000">SECRET</A>
        <DT><A HREF="https://key:SECRET@example.invalid" ADD_DATE="1700000000">SECRET</A>
        <DT><A HREF="https://example.invalid/SECRET">SECRET</A></DL>"""
        row, = self.run_adapter("chrome", html)
        self.assertEqual(row["title"], "A & B")
        self.assertEqual(row["text"], "URL: https://example.invalid/home")
        self.assertEqual(row["timestamp"], "2023-11-14T22:13:20+00:00")
        before = self.output.stat().st_ino
        self.run_adapter("chrome", html)
        self.assertEqual(before, self.output.stat().st_ino)
        self.run_adapter("chrome", "<html>SECRET</html>", ok=False)
        self.run_adapter("chrome", html + '<a href="SECRET">', ok=False)

    def test_safari_binary_and_xml_reading_list_only(self):
        item = dict(WebBookmarkUUID="ref", URIDictionary={"title": "Plants"},
                    ReadingList=dict(DateAdded=datetime(2025, 4, 2, 3, 2, 1), PreviewText="SECRET"),
                    URLString="https://example.invalid/read?auth=SECRET")
        data = {"Children": [{"Children": [item]}, dict(item, ReadingList={}, Title="SECRET"),
                             dict(item, URLString="file:///SECRET")]}
        row, = self.run_adapter("safari", plistlib.dumps(data, fmt=plistlib.FMT_BINARY))
        self.assertEqual(row["timestamp"], "2025-04-02T03:02:01+00:00")
        self.assertEqual(row["text"], "URL: https://example.invalid/read")
        self.assertEqual(row["title"], "Plants")
        self.assertEqual([row], self.run_adapter("safari", plistlib.dumps(data, fmt=plistlib.FMT_XML)))
        self.run_adapter("safari", b"<plist>SECRET", ok=False)
        self.run_adapter("safari", b"bplist00SECRET", ok=False)

    def test_strava_english_csv_duplicate_headers_utc_and_offsets(self):
        csv = """Activity ID,Activity Date,Activity Name,Activity Type,Elapsed Time,Distance,Private Note,Distance,Elapsed Time
22,"Jan 10, 2026, 3:04:05 PM","Morning, loop",Run,123,1.6,SECRET,1600.0,123.0
23,2026-01-11T09:45:00+08:00,Downhill,Ride,52,1.3,SECRET,1300,52.0
"""
        run, ride = self.run_adapter("strava", "\ufeff" + csv)
        self.assertEqual(run["title"], "Morning, loop")
        self.assertEqual(run["text"], "Strava: Run · 123 s")
        self.assertEqual(run["timestamp"], "2026-01-10T15:04:05+00:00")
        self.assertEqual(ride["timestamp"], "2026-01-11T01:45:00+00:00")
        self.run_adapter("strava", csv + "24,incomplete", ok=False)
        self.run_adapter("strava", csv.replace("3:04:05", "99:04:05"), ok=False)
        self.assertEqual(self.output.stat().st_mode & 0o777, 0o600)

    def test_replay_two_thousand_and_one_records_and_link_denial(self):
        data = "Activity ID,Activity Date,Activity Name,Activity Type\n" + "".join(
            f"{i},2026-04-30T08:00:00Z,Run {i},Run\n" for i in range(2001))
        self.assertEqual(len(self.run_adapter("strava", data)), 2000)
        self.assertEqual(history.export("strava", self.input, self.output, "test1"), (2001, 2))
        self.assertEqual(len(publish.batch((self.root / "feed-0002.posfeed").read_bytes())[0]), 1)
        link = self.root / "alias"
        link.symlink_to(self.input)
        with self.assertRaises(OSError):
            history.export("strava", link, self.output, "test1")


if __name__ == "__main__":
    unittest.main()
