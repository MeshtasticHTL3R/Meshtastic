"""Prüfung einer Messung gegen das gemeinsame JSON-Datenformat v1 (docs/architektur.md)."""

from __future__ import annotations

import math
import uuid
from datetime import datetime, timezone

SCHEMA_VERSION = 1

FIELDS = (
    "schemaVersion", "measurementId", "roomId", "nodeId", "measuredAt",
    "co2Ppm", "temperatureC", "humidityPct", "windowOpen",
)


class ValidationError(Exception):
    """Ungültige Messung. `code` landet im Fehlerobjekt der HTTP-Antwort."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _is_number(value) -> bool:
    # bool ist in Python eine Unterklasse von int und zählt hier nicht als Zahl
    return type(value) in (int, float) and math.isfinite(value)


def parse_measured_at(value) -> datetime:
    """ISO-8601-Zeitstempel in UTC mit Z, optional mit Sekundenbruchteilen."""
    if not isinstance(value, str) or not value.endswith("Z") or "T" not in value:
        raise ValidationError("invalid_measurement",
                              "measuredAt muss ein UTC-Zeitstempel mit Z sein, z. B. 2026-11-24T13:30:00Z")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError:
        raise ValidationError("invalid_measurement", f"measuredAt ist kein gültiger Zeitstempel: {value}") from None
    return parsed.astimezone(timezone.utc)


def validate_measurement(data) -> dict:
    """Prüft eine Messung und gibt sie unverändert als dict zurück.

    Wirft ValidationError bei fehlenden, unbekannten oder ungültigen Feldern.
    """
    if not isinstance(data, dict):
        raise ValidationError("invalid_measurement", "Der Request-Body muss genau ein JSON-Objekt sein")

    missing = [f for f in FIELDS if f not in data]
    if missing:
        raise ValidationError("invalid_measurement", f"Pflichtfelder fehlen: {', '.join(missing)}")
    unknown = [f for f in data if f not in FIELDS]
    if unknown:
        raise ValidationError("invalid_measurement", f"Unbekannte Felder: {', '.join(unknown)}")

    if type(data["schemaVersion"]) is not int or data["schemaVersion"] != SCHEMA_VERSION:
        raise ValidationError("unsupported_schema_version",
                              f"schemaVersion muss {SCHEMA_VERSION} sein, erhalten: {data['schemaVersion']!r}")

    try:
        uuid.UUID(data["measurementId"])
    except (ValueError, TypeError, AttributeError):
        raise ValidationError("invalid_measurement", "measurementId muss eine UUID sein") from None

    for key in ("roomId", "nodeId"):
        if not isinstance(data[key], str) or not data[key].strip():
            raise ValidationError("invalid_measurement", f"{key} muss eine nicht leere Zeichenkette sein")

    parse_measured_at(data["measuredAt"])

    if type(data["co2Ppm"]) is not int or data["co2Ppm"] < 0:
        raise ValidationError("invalid_measurement", "co2Ppm muss eine nicht negative Ganzzahl sein")
    if not _is_number(data["temperatureC"]):
        raise ValidationError("invalid_measurement", "temperatureC muss eine endliche Zahl sein")
    if not _is_number(data["humidityPct"]) or not 0 <= data["humidityPct"] <= 100:
        raise ValidationError("invalid_measurement", "humidityPct muss eine Zahl von 0 bis 100 sein")
    if type(data["windowOpen"]) is not bool:
        raise ValidationError("invalid_measurement", "windowOpen muss true oder false sein")

    return data
