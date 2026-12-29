"""Synthetic, explicitly selected Home Assistant history."""
from datetime import datetime, timedelta, timezone


def cases():
    stamp = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    history = [
        [dict(entity_id="sensor.study_temperature", state="21.5", last_changed=stamp, attributes={})],
        [dict(entity_id="light.study", state="on", last_changed=stamp, attributes={})],
    ]
    return {
        "home-assistant": dict(
            job=dict(account="https://house.example.invalid#light.study,sensor.study_temperature"),
            replies=[("house.example.invalid", "GET /api/history/period/", history)],
            expected=["sensor.study_temperature · 21.5", "light.study · on"],
        ),
    }
