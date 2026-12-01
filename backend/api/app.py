"""
Messdaten vom Gateway übernehmen und verarbeiten.
Schnittstelle laut docs/architektur.md:
POST /api/v1/measurements   genau ein Messobjekt im JSON-Format v1
"""

from __future__ import annotations

import logging
from pathlib import Path

from flask import Flask, jsonify, request

from .rooms import RoomRegistry
from .store import InMemoryStore, StorageUnavailable
from .validation import ValidationError, validate_measurement

DEFAULT_ROOMS_FILE = Path(__file__).resolve().parents[1] / "rooms.json"

log = logging.getLogger("backend")


def error(status: int, code: str, message: str):
    return jsonify({"error": {"code": code, "message": message}}), status


def create_app(rooms: RoomRegistry | None = None, store=None) -> Flask:
    app = Flask(__name__)
    app.json.sort_keys = False
    app.config["ROOMS"] = rooms or RoomRegistry.from_file(DEFAULT_ROOMS_FILE)
    app.config["STORE"] = store or InMemoryStore()

    @app.post("/api/v1/measurements")
    def receive_measurement():
        rooms: RoomRegistry = app.config["ROOMS"]
        store = app.config["STORE"]

        # 1. JSON lesen
        if not request.is_json:
            return error(400, "invalid_json", "Content-Type muss application/json sein")
        data = request.get_json(silent=True)
        if data is None:
            return error(400, "invalid_json", "Der Request-Body ist kein gültiges JSON")

        # 2. Format v1 prüfen und 3. Raum-Node-Zuordnung prüfen
        try:
            measurement = validate_measurement(data)
            rooms.check_assignment(measurement["roomId"], measurement["nodeId"])
        except ValidationError as e:
            log.warning("Messung abgelehnt (%s): %s", e.code, e.message)
            return error(400, e.code, e.message)

        # 4. Doppelte Übertragungen erkennen und speichern
        mid = measurement["measurementId"]
        try:
            existing = store.get(mid)
            if existing is not None:
                if existing == measurement:
                    return jsonify({"measurementId": mid}), 200
                log.warning("Konflikt: ID %s mit anderem Inhalt", mid)
                return error(409, "measurement_conflict",
                             f"Die measurementId {mid} gehört bereits zu einer anderen Messung")
            store.add(measurement)
        except StorageUnavailable as e:
            log.error("Speicherung nicht möglich: %s", e)
            return error(503, "storage_unavailable", "Speicherung vorübergehend nicht möglich")

        log.info("Messung %s für Raum %s von %s übernommen", mid, measurement["roomId"], measurement["nodeId"])
        return jsonify({"measurementId": mid}), 201

    @app.errorhandler(404)
    def not_found(_):
        return error(404, "not_found", "Unbekannter Endpunkt")

    @app.errorhandler(405)
    def method_not_allowed(_):
        return error(405, "method_not_allowed", "HTTP-Methode für diesen Endpunkt nicht erlaubt")

    return app
