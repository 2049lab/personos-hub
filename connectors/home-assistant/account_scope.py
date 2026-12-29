"""Collect a bounded history of explicitly selected Home Assistant entities."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import re

NAME = "home-assistant"
MAX_ENTITIES = 8
MAX_CHANGES = 48
METRICS = {"temperature", "humidity", "illuminance", "co2", "carbon_dioxide", "pm25", "pm2_5",
           "pm10", "power", "energy"}
SENSITIVE = {
    "alarm", "camera", "door", "doorbell", "entry", "face", "garage", "gate", "gps", "latitude",
    "location", "lock", "longitude", "motion", "occupancy", "person", "presence", "security",
    "tracker", "unlock", "zone",
}
NUMBER = re.compile(r"[+-]?[0-9]{1,15}(?:\.[0-9]{1,12})?")


def selection(scope: str) -> list[str]:
    entities = scope.split(",")
    if not 1 <= len(entities) <= MAX_ENTITIES or len(set(entities)) != len(entities):
        raise ValueError("Choose up to eight distinct entities.")
    for entity in entities:
        if len(entity) > 120 or not re.fullmatch(r"(sensor|light|fan)\.[a-z0-9]+(?:_[a-z0-9]+)*", entity):
            raise ValueError("Unsupported Home Assistant entity.")
        domain, name = entity.split(".")
        if SENSITIVE.intersection(name.split("_")):
            raise ValueError("Security and location entities are excluded.")
        if domain == "sensor" and not any(name == metric or name.endswith("_" + metric) for metric in METRICS):
            raise ValueError("Choose an environmental or energy sensor.")
    return sorted(entities)


def changes(group: list, start: datetime, end: datetime) -> list[dict]:
    entity = group[0]["entity_id"]
    samples = {}
    for item in group:
        if not isinstance(item, dict) or item.get("entity_id") != entity:
            raise ValueError("Unexpected Home Assistant history group.")
        when = datetime.fromisoformat(item["last_changed"])
        if when.tzinfo is None:
            raise ValueError("Missing state time zone.")
        when = when.astimezone(timezone.utc)
        if not start <= when <= end:
            continue
        value = item["state"]
        if not isinstance(value, str):
            raise ValueError("Invalid Home Assistant state.")
        if value not in {"unknown", "unavailable"}:
            valid = NUMBER.fullmatch(value) if entity.startswith("sensor.") else value in {"on", "off"}
            if not valid:
                raise ValueError("Unexpected sensor or power state.")
        if samples.setdefault(when, value) != value:
            raise ValueError("Inconsistent state history.")

    rows = []
    previous = None
    for when, value in sorted(samples.items()):
        if value == previous:
            continue
        previous = value
        if value in {"unknown", "unavailable"}:
            continue
        # Keep subsecond precision in the identity even when the host rounds display time.
        stamp = when.isoformat(timespec="microseconds")
        rows.append(dict(id=f"{entity}/{stamp}", title=f"Home Assistant · {entity}",
                         text=f"{entity} · {value}", timestamp=stamp))
    return rows[-MAX_CHANGES:]


def read(get, scope: str, now: datetime) -> tuple[str, list[dict]]:
    entities = selection(scope)
    if now.tzinfo is None:
        raise ValueError("Missing time zone.")
    end = now.astimezone(timezone.utc)
    start = end - timedelta(days=1)
    history = get("/api/history/period/" + start.isoformat(), {
        "filter_entity_id": ",".join(entities),
        "end_time": end.isoformat(),
        "no_attributes": "1",
        "skip_initial_state": "1",
        "significant_changes_only": "0",
    })
    if not isinstance(history, list) or len(history) > len(entities):
        raise ValueError("Invalid Home Assistant history.")
    allowed = set(entities)
    rows = []
    for group in history:
        if not isinstance(group, list) or not group or not isinstance(group[0], dict):
            raise ValueError("Malformed Home Assistant history.")
        entity = group[0].get("entity_id")
        if entity not in allowed:
            raise ValueError("Unexpected or duplicate Home Assistant entity.")
        allowed.remove(entity)
        rows.extend(changes(group, start, end))
    return "home", sorted(rows, key=lambda row: (row["timestamp"], row["id"]))
