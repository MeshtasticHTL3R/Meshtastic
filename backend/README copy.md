# Backend

Hier liegt der Code zur Übernahme, Verarbeitung und Speicherung der Messdaten.

## Datenübernahme · H‑06

[MES‑42](https://topocheckdiplomarbeit.atlassian.net/browse/MES-42) setzt die Schnittstelle **Gateway → Backend** aus der [Architektur](../docs/architektur.md#gateway--backend) um. Das Backend nimmt Messungen im [JSON-Datenformat v1](../docs/architektur.md#gemeinsames-json-datenformat-v1) an, prüft sie, ordnet sie einem Raum zu und legt sie ab. Die Ablage liegt vorerst im Arbeitsspeicher. Die dauerhafte Speicherung in SQLite folgt in H‑07.

| Datei | Aufgabe |
| --- | --- |
| [api/app.py](api/app.py) | HTTP-Endpunkt und Ablauf der Verarbeitung |
| [api/validation.py](api/validation.py) | Prüfung gegen das JSON-Format v1 |
| [api/rooms.py](api/rooms.py) | Raumkonfiguration und Raum-Node-Zuordnung |
| [api/store.py](api/store.py) | Ablage der Messungen, wird in H‑07 durch SQLite ersetzt |
| [rooms.json](rooms.json) | Räume und zugehörige Meshtastic-Node-IDs |
| [tests/](tests/) | Automatische Tests |

### Einrichten und starten

Führe die Befehle im Projektordner `Meshtastic` aus.

```powershell
py -3.12 -m pip install -r backend\requirements.txt
py -3.12 backend\run.py
```

Das Backend läuft danach auf `http://localhost:8000` und schreibt jede angenommene oder abgelehnte Messung ins Terminal. Mit `Strg + C` beendest du es.

### Testen

```powershell
py -3.12 -m pytest backend -v
```

Die Tests decken gültige Messungen, Zeitstempel, Wiederholungen, mehrere Raum-Nodes, die Raumzuordnung und alle Fehlerfälle ab. Ein Test schickt außerdem 60 Messungen aus dem [Messwertgenerator](../simulator/generator/README.md) durch die Schnittstelle.

Für einen Test mit laufendem Backend öffnest du ein zweites Terminal und schickst Messungen aus dem Generator:

```powershell
py -3.12 simulator\generator\sensor_generator.py --count 3 --interval 1 |
  ForEach-Object { Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/measurements -ContentType "application/json" -Body $_ }
```

Jede Messung liefert ihre `measurementId` zurück. Im Backend-Terminal erscheint pro Messung `Messung … für Raum … übernommen`.

### Schnittstelle

`POST /api/v1/measurements` mit `Content-Type: application/json` nimmt genau ein Messobjekt entgegen.

```json
{
  "schemaVersion": 1,
  "measurementId": "79ed8360-6341-4b35-b1e7-aa818837d776",
  "roomId": "raum-1",
  "nodeId": "!00000010",
  "measuredAt": "2026-11-24T13:30:00Z",
  "co2Ppm": 980,
  "temperatureC": 22.4,
  "humidityPct": 45.2,
  "windowOpen": false
}
```

Die Verarbeitung läuft in dieser Reihenfolge:

1. **JSON lesen.** Der Body muss gültiges JSON mit `Content-Type: application/json` sein.
2. **Format prüfen.** Alle neun Felder sind Pflicht, unbekannte Felder werden abgelehnt. Es gelten die Regeln aus der Architektur: `co2Ppm` nicht negative Ganzzahl, `temperatureC` endliche Zahl, `humidityPct` von 0 bis 100, `windowOpen` Boolean.
3. **Zeitstempel übernehmen.** `measuredAt` muss ein UTC-Zeitstempel mit `Z` sein und wird unverändert übernommen. Sekundenbruchteile sind erlaubt.
4. **Raum zuordnen.** `roomId` muss in [rooms.json](rooms.json) stehen, und `nodeId` muss diesem Raum zugeordnet sein.
5. **Doppelte Übertragung erkennen.** Eine bereits gespeicherte identische Messung wird nicht noch einmal abgelegt.

| Status | Bedeutung | Antwort |
| --- | --- | --- |
| `201 Created` | Messung übernommen | `{"measurementId":"…"}` |
| `200 OK` | Identische Messung war bereits gespeichert | `{"measurementId":"…"}` |
| `400 Bad Request` | Messung ungültig, siehe Fehlercodes | Fehlerobjekt |
| `409 Conflict` | Dieselbe `measurementId` gehört zu einer anderen Messung | Fehlerobjekt |
| `503 Service Unavailable` | Speicherung vorübergehend nicht möglich | Fehlerobjekt |

Fehlerantworten haben immer diese Form:

```json
{"error":{"code":"room_node_mismatch","message":"Node '!00000010' gehört zu Raum 'raum-1', nicht zu 'raum-2'"}}
```

| Fehlercode | Status | Ursache |
| --- | --- | --- |
| `invalid_json` | 400 | Kein gültiges JSON oder falscher Content-Type |
| `invalid_measurement` | 400 | Pflichtfeld fehlt, unbekanntes Feld oder ungültiger Wert |
| `unsupported_schema_version` | 400 | `schemaVersion` ist nicht `1` |
| `unknown_room` | 400 | `roomId` ist nicht konfiguriert |
| `unknown_node` | 400 | `nodeId` ist keinem Raum zugeordnet |
| `room_node_mismatch` | 400 | `nodeId` gehört zu einem anderen Raum |
| `measurement_conflict` | 409 | ID bereits mit anderem Inhalt gespeichert |
| `storage_unavailable` | 503 | Ablage nicht erreichbar |

Bei `400` und `409` soll der Gateway-Adapter den Fehler protokollieren. Bei `503` oder Timeout sendet er dieselbe Messung nach einer Wartezeit erneut.

### Räume konfigurieren

[rooms.json](rooms.json) legt fest, welche Node zu welchem Raum gehört. Eine Node darf nur einem Raum zugeordnet sein. Die Standardwerte passen zu den Räumen des Messwertgenerators. Für echte Räume trägst du die Raum-IDs ein und startest den Generator mit denselben IDs, z. B. `--rooms 5cn,5ahit,5bhit`.

```json
{ "roomId": "5cn", "name": "5CN", "nodeIds": ["!00000010"] }
```
