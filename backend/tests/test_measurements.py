"""Tests für H-06 (MES-42). Ausführen im Projektordner: py -3.12 -m pytest backend -v"""

import copy
import json
import uuid

import pytest

from api.app import create_app
from api.rooms import Room, RoomRegistry
from api.store import InMemoryStore, StorageUnavailable

URL = "/api/v1/measurements"

# Beispiel aus docs/architektur.md (mit Raum aus der Test-Raumkonfiguration)
BEISPIEL = {
    "schemaVersion": 1,
    "measurementId": "79ed8360-6341-4b35-b1e7-aa818837d776",
    "roomId": "5cn",
    "nodeId": "!00000010",
    "measuredAt": "2026-11-24T13:30:00Z",
    "co2Ppm": 980,
    "temperatureC": 22.4,
    "humidityPct": 45.2,
    "windowOpen": False,
}

ROOMS = RoomRegistry([
    Room("5cn", "5CN", ("!00000010",)),
    Room("raum-2", "Raum 2", ("!00000011",)),
    Room("raum-3", "Raum 3", ("!00000012",)),
])


@pytest.fixture
def store():
    return InMemoryStore()


@pytest.fixture
def client(store):
    app = create_app(rooms=ROOMS, store=store)
    app.config["TESTING"] = True
    return app.test_client()


def messung(**changes):
    m = copy.deepcopy(BEISPIEL)
    m.update(changes)
    return m


def assert_error(response, status, code):
    assert response.status_code == status
    body = response.get_json()
    assert body["error"]["code"] == code
    assert body["error"]["message"]


# Datenübernahme

def test_gueltige_messung_wird_uebernommen(client, store):
    r = client.post(URL, json=BEISPIEL)
    assert r.status_code == 201
    assert r.get_json() == {"measurementId": BEISPIEL["measurementId"]}
    assert store.get(BEISPIEL["measurementId"]) == BEISPIEL


def test_zeitstempel_wird_uebernommen(client, store):
    client.post(URL, json=messung(measuredAt="2026-12-01T07:45:12Z"))
    assert store.get(BEISPIEL["measurementId"])["measuredAt"] == "2026-12-01T07:45:12Z"


def test_zeitstempel_mit_sekundenbruchteilen(client):
    r = client.post(URL, json=messung(measuredAt="2026-12-01T07:45:12.250Z"))
    assert r.status_code == 201


def test_identische_wiederholung_liefert_200(client, store):
    assert client.post(URL, json=BEISPIEL).status_code == 201
    r = client.post(URL, json=BEISPIEL)
    assert r.status_code == 200
    assert r.get_json() == {"measurementId": BEISPIEL["measurementId"]}
    assert store.count() == 1


def test_gleiche_id_anderer_inhalt_liefert_409(client, store):
    client.post(URL, json=BEISPIEL)
    r = client.post(URL, json=messung(co2Ppm=1200))
    assert_error(r, 409, "measurement_conflict")
    assert store.get(BEISPIEL["measurementId"])["co2Ppm"] == 980


def test_speicherfehler_liefert_503(client):
    class KaputterSpeicher(InMemoryStore):
        def add(self, measurement):
            raise StorageUnavailable("Datenbank gesperrt")

    app = create_app(rooms=ROOMS, store=KaputterSpeicher())
    r = app.test_client().post(URL, json=BEISPIEL)
    assert_error(r, 503, "storage_unavailable")


# Raumzuordnung und mehrere Raum-Nodes

def test_mehrere_raum_nodes_werden_richtig_zugeordnet(client, store):
    nodes = {"5cn": "!00000010", "raum-2": "!00000011", "raum-3": "!00000012"}
    for runde in range(5):
        for room_id, node_id in nodes.items():
            m = messung(measurementId=str(uuid.uuid4()), roomId=room_id, nodeId=node_id,
                        measuredAt=f"2026-12-01T08:00:{runde:02d}Z")
            assert client.post(URL, json=m).status_code == 201
    assert store.count() == 15
    for room_id, node_id in nodes.items():
        im_raum = store.by_room(room_id)
        assert len(im_raum) == 5
        assert {m["nodeId"] for m in im_raum} == {node_id}
        assert im_raum[0]["measuredAt"] == "2026-12-01T08:00:04Z"  # neueste zuerst


def test_unbekannter_raum(client):
    assert_error(client.post(URL, json=messung(roomId="keller")), 400, "unknown_room")


def test_unbekannte_node(client):
    assert_error(client.post(URL, json=messung(nodeId="!000000ff")), 400, "unknown_node")


def test_node_gehoert_zu_anderem_raum(client, store):
    r = client.post(URL, json=messung(roomId="raum-2", nodeId="!00000010"))
    assert_error(r, 400, "room_node_mismatch")
    assert store.count() == 0


def test_raumkonfiguration_aus_datei_ist_gueltig():
    from api.app import DEFAULT_ROOMS_FILE
    registry = RoomRegistry.from_file(DEFAULT_ROOMS_FILE)
    # passt zu den Standard-Räumen des Messwertgenerators (H-05)
    assert registry.check_assignment("raum-1", "!00000010").name == "Raum 1"
    assert registry.check_assignment("raum-3", "!00000012")


def test_node_in_zwei_raeumen_wird_abgelehnt():
    with pytest.raises(ValueError):
        RoomRegistry([Room("a", "A", ("!1",)), Room("b", "B", ("!1",))])


# Fehlerfälle: ungültige oder unvollständige Datensätze

@pytest.mark.parametrize("feld", list(BEISPIEL))
def test_fehlendes_pflichtfeld(client, feld, store):
    m = messung()
    del m[feld]
    assert_error(client.post(URL, json=m), 400, "invalid_measurement")
    assert store.count() == 0


@pytest.mark.parametrize("feld, wert", [
    ("measurementId", "keine-uuid"),
    ("measurementId", 123),
    ("roomId", ""),
    ("nodeId", None),
    ("measuredAt", "2026-11-24 13:30:00"),
    ("measuredAt", "2026-11-24T13:30:00+01:00"),
    ("measuredAt", "2026-13-40T99:00:00Z"),
    ("measuredAt", 1732455000),
    ("co2Ppm", -1),
    ("co2Ppm", 980.5),
    ("co2Ppm", "980"),
    ("co2Ppm", True),
    ("temperatureC", "22,4"),
    ("temperatureC", None),
    ("humidityPct", 100.1),
    ("humidityPct", -0.1),
    ("windowOpen", "false"),
    ("windowOpen", 0),
])
def test_ungueltiger_wert(client, feld, wert):
    assert_error(client.post(URL, json=messung(**{feld: wert})), 400, "invalid_measurement")


def test_nicht_endliche_zahl(client):
    body = json.dumps(BEISPIEL).replace("22.4", "NaN")
    r = client.post(URL, data=body, content_type="application/json")
    assert r.status_code == 400


def test_falsche_schema_version(client):
    assert_error(client.post(URL, json=messung(schemaVersion=2)), 400, "unsupported_schema_version")


def test_unbekanntes_zusatzfeld(client):
    assert_error(client.post(URL, json=messung(battery=87)), 400, "invalid_measurement")


def test_kaputtes_json(client):
    r = client.post(URL, data='{"schemaVersion": 1,', content_type="application/json")
    assert_error(r, 400, "invalid_json")


def test_falscher_content_type(client):
    r = client.post(URL, data=json.dumps(BEISPIEL), content_type="text/plain")
    assert_error(r, 400, "invalid_json")


def test_liste_statt_objekt(client):
    assert_error(client.post(URL, json=[BEISPIEL]), 400, "invalid_measurement")


def test_falsche_methode_und_pfad(client):
    assert client.get(URL).status_code == 405
    assert_error(client.post("/api/v1/messungen", json=BEISPIEL), 404, "not_found")


# Zusammenspiel mit dem Messwertgenerator

def test_messungen_aus_generator_werden_angenommen(store):
    import random
    import sys
    from datetime import datetime, timedelta, timezone
    from pathlib import Path

    generator_dir = Path(__file__).resolve().parents[2] / "simulator" / "generator"
    if not (generator_dir / "sensor_generator.py").is_file():
        pytest.skip("Messwertgenerator aus H-05 nicht vorhanden")
    sys.path.insert(0, str(generator_dir))
    import sensor_generator as sg

    app = create_app(store=store)  # echte rooms.json
    client = app.test_client()
    nodes = sg.create_nodes(sg.DEFAULT_ROOMS)
    rng = random.Random(1)
    start = datetime(2026, 12, 1, 8, 0, tzinfo=timezone.utc)
    for i in range(20):
        for node in nodes:
            r = client.post(URL, data=sg.to_json(node.step(rng, start + timedelta(seconds=10 * i))),
                            content_type="application/json")
            assert r.status_code == 201, r.get_json()
    assert store.count() == 60
