"""Ablage der übernommenen Messungen.

H-06 verwendet einen Speicher im Arbeitsspeicher.
"""

from __future__ import annotations

import threading

from .validation import parse_measured_at


class StorageUnavailable(Exception):
    """Speicherung ist vorübergehend nicht möglich (führt zu HTTP 503)."""


class InMemoryStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._by_id: dict[str, dict] = {}

    def get(self, measurement_id: str) -> dict | None:
        with self._lock:
            return self._by_id.get(measurement_id)

    def add(self, measurement: dict) -> None:
        with self._lock:
            self._by_id[measurement["measurementId"]] = measurement

    def by_room(self, room_id: str) -> list[dict]:
        """Messungen eines Raums, neueste zuerst."""
        with self._lock:
            items = [m for m in self._by_id.values() if m["roomId"] == room_id]
        # gleichzeitige Messungen nach ID aufsteigend, dann stabil nach Zeit absteigend
        items.sort(key=lambda m: m["measurementId"])
        items.sort(key=lambda m: parse_measured_at(m["measuredAt"]), reverse=True)
        return items

    def count(self) -> int:
        with self._lock:
            return len(self._by_id)
