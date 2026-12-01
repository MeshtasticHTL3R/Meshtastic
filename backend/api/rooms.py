"""Raumkonfiguration: welche Meshtastic-Node-ID gehört zu welchem Raum."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .validation import ValidationError


@dataclass(frozen=True)
class Room:
    room_id: str
    name: str
    node_ids: tuple[str, ...]


class RoomRegistry:
    def __init__(self, rooms: list[Room]):
        self._rooms = {r.room_id: r for r in rooms}
        self._room_by_node: dict[str, str] = {}
        for room in rooms:
            for node_id in room.node_ids:
                if node_id in self._room_by_node:
                    raise ValueError(f"Node {node_id} ist mehreren Räumen zugeordnet")
                self._room_by_node[node_id] = room.room_id

    @classmethod
    def from_file(cls, path: str | Path) -> "RoomRegistry":
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        rooms = [Room(r["roomId"], r["name"], tuple(r["nodeIds"])) for r in data["rooms"]]
        return cls(rooms)

    def rooms(self) -> list[Room]:
        return list(self._rooms.values())

    def check_assignment(self, room_id: str, node_id: str) -> Room:
        """Prüft, ob die Node laut Konfiguration zu diesem Raum gehört."""
        room = self._rooms.get(room_id)
        if room is None:
            raise ValidationError("unknown_room", f"Raum {room_id!r} ist nicht konfiguriert")
        expected = self._room_by_node.get(node_id)
        if expected is None:
            raise ValidationError("unknown_node", f"Node {node_id!r} ist keinem Raum zugeordnet")
        if expected != room_id:
            raise ValidationError("room_node_mismatch",
                                  f"Node {node_id!r} gehört zu Raum {expected!r}, nicht zu {room_id!r}")
        return room
