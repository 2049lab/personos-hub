"""Bounded Home Assistant history, using a stub GET and no connected accounts."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
reader = runpy.run_path(str(ROOT / "connectors/home-assistant/account_scope.py"))
read = reader["read"]
NOW = datetime(2026, 5, 15, 10, 30, tzinfo=timezone.utc)
START = NOW - timedelta(days=1)
SENSOR = "sensor.office_temperature"
LIGHT = "light.desk"


def item(entity=LIGHT, state="on", at=START + timedelta(hours=1), **extra):
    return dict(entity_id=entity, state=state, last_changed=at.isoformat(), **extra)


class HomeAssistantTests(unittest.TestCase):
    def test_one_filtered_get_no_attributes_or_context(self):
        get = Mock(return_value=[
            [item(SENSOR, "21.25", attributes={"private": "excluded"}, context={"user_id": "excluded"})],
            [item(LIGHT), item(LIGHT, "off", NOW)],
        ])
        owner, rows = read(get, SENSOR + "," + LIGHT, NOW)
        get.assert_called_once_with("/api/history/period/" + START.isoformat(), {
            "filter_entity_id": LIGHT + "," + SENSOR,
            "end_time": NOW.isoformat(), "no_attributes": "1", "skip_initial_state": "1",
            "significant_changes_only": "0",
        })
        self.assertEqual(owner, "home")
        self.assertEqual([row["text"] for row in rows], [
            "light.desk · on", "sensor.office_temperature · 21.25", "light.desk · off",
        ])
        self.assertTrue(all(set(row) == {"id", "title", "text", "timestamp"} for row in rows))
        self.assertNotIn("excluded", json.dumps(rows))
        self.assertEqual(len({r["id"] for r in rows}), len(rows))

    def test_scope_rejected_before_request(self):
        get = Mock()
        for scope in [
            "", "*", "light.*", "light.desk,", "light.desk,light.desk", "fan.desk, light.main",
            "person.example", "alarm_control_panel.office", "device_tracker.mobile", "camera.test",
            "light.doorbell", "lock.main", "sensor.latitude", "sensor.location_temperature",
            "sensor.gps_power", "sensor.motion_energy", "switch.relay", "binary_sensor.presence",
            "sensor.arbitrary", "light.desk?other=true", "light.desk\n", "fan." + "a" * 122,
            ",".join(f"light.fixture_{n}" for n in range(9)),
        ]:
            with self.subTest(scope=scope), self.assertRaises(ValueError):
                read(get, scope, NOW)
        get.assert_not_called()

    def test_replay_preserves_exact_change_identity_and_ignores_noise(self):
        first = START + timedelta(hours=3)
        second = first + timedelta(microseconds=1)
        group = [
            item(at=first), item(at=first.astimezone(timezone(timedelta(hours=8)))),
            item(state="off", at=second), item(state="off", at=second + timedelta(minutes=5)),
            item(state="unknown", at=second + timedelta(hours=1)),
            item(state="unavailable", at=second + timedelta(hours=2)),
            item(at=START - timedelta(seconds=1)), item(at=NOW + timedelta(days=1)),
        ]
        _, rows = read(Mock(return_value=[group[::-1]]), LIGHT, NOW)
        self.assertEqual(len(rows), 2)
        self.assertNotEqual(rows[0]["id"], rows[1]["id"])
        self.assertIn("light.desk", rows[0]["id"])
        self.assertIn(".000001", rows[1]["id"])
        _, replay = read(Mock(return_value=[group]), LIGHT + ",fan.desk", NOW + timedelta(minutes=15))
        self.assertEqual(replay, rows)
        _, fan = read(Mock(return_value=[[item("fan.desk", at=first)]]), "fan.desk", NOW)
        self.assertNotEqual(rows[0]["id"], fan[0]["id"])

    def test_sensor_limits_and_order_are_independent_for_each_entity(self):
        names = ["sensor.office_" + suffix for suffix in
                 ("temperature", "humidity", "co2", "carbon_dioxide", "pm2_5", "illuminance", "power", "energy")]
        history = [[item(name, str(n), START + timedelta(minutes=n)) for n in range(60)] for name in names]
        owner, rows = read(Mock(return_value=history), ",".join(names), NOW)
        self.assertEqual(len(rows), 8 * 48)
        self.assertEqual(len({r["id"] for r in rows}), len(rows))
        self.assertTrue(rows[0]["text"].endswith(" · 12"))
        self.assertTrue(rows[-1]["text"].endswith(" · 59"))
        self.assertEqual(read(Mock(return_value=history[::-1]), ",".join(names[::-1]), NOW), (owner, rows))

    def test_malformed_or_unselected_data_rejects_the_batch(self):
        for batch in [
            {"error": "failure"}, [[]], [[None]], [[item("light.neighbor")]],
            [[item(), item(SENSOR, "10")]], [[item()], [item()]], [[item(), item(state="off")]],
            [[item(state="a private label")]], [[item(state=42)]], [[item(at=NOW.replace(tzinfo=None))]],
            [[item()], [item(SENSOR, "22.2,114.1")]], [[item(SENSOR, "NaN")]],
        ]:
            with self.subTest(batch=batch), self.assertRaises(ValueError):
                read(Mock(return_value=batch), LIGHT + "," + SENSOR, NOW)
        with self.assertRaises(PermissionError):
            read(Mock(side_effect=PermissionError()), SENSOR, NOW)
        self.assertEqual(read(Mock(return_value=[]), LIGHT, NOW), ("home", []))


if __name__ == "__main__":
    unittest.main()
