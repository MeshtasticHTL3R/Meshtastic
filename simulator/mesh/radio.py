"""Compact H05 JSON for Meshtastic text packets."""
import json

FIELDS = {"v": "schemaVersion", "t": "measuredAt", "c": "co2Ppm",
          "temp": "temperatureC", "h": "humidityPct", "w": "windowOpen"}


def encode(measurement):
    return json.dumps({key: measurement[name] for key, name in FIELDS.items()},
                      separators=(",", ":"), allow_nan=False)


def decode(text, sender, generator):
    data = json.loads(text)
    if data.keys() != FIELDS.keys() or sender["role"] != "room":
        raise ValueError("Invalid sensor packet")
    result = {name: data[key] for key, name in FIELDS.items()}
    result.update(nodeId=sender["nodeId"], roomId=sender["roomId"],
                  measurementId=generator.measurement_id(sender["nodeId"], data["t"]))
    generator.validate(result)
    return result
