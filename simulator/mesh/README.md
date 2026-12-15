# H03 · Vier virtuelle Geräte starten

Im Projektordner die [H02-Umgebung](../README.md) einrichten. Docker Desktop muss laufen. Einen vorhandenen H02-Lauf mit `exit` beenden, da alle Szenarien denselben Container und dieselben Ports nutzen.

```powershell
docker version
$python = '..\Meshtasticator\.venv\Scripts\python.exe'
& $python -X utf8 simulator/mesh/start_mesh.py
```

Am Prompt `(Cmd)` nach der Knotenerkennung die Teilnehmer mit `nodes 0` bis `nodes 3` einzeln abfragen. Die Zahlen sind Simulator-Indizes.

```text
dm 0 3 Raum_1
dm 1 3 Raum_2
dm 2 3 Raum_3
dm 3 0 Antwort_1
dm 3 1 Antwort_2
dm 3 2 Antwort_3
exit
```

## Empfang prüfen

Die folgenden Läufe einzeln ausführen. Jeder wartet 45 Sekunden auf die Knotenerkennung. Pro Nachricht sind bis zu 60 Sekunden für den Empfang vorgesehen.

```powershell
& $python -X utf8 -u simulator/mesh/start_mesh.py --check
& $python -X utf8 -u simulator/mesh/start_mesh.py --relay --check
```

Der erste Lauf erwartet sechs RX-Zeilen, der zweite zwei RX-Zeilen und jeweils Node 1 unter `Transmitters`. Beide müssen mit Exitcode 0 enden. Bei einem Fehler die letzte Ausgabe im [Testprotokoll](testprotokoll.md) festhalten. Für eine grafische Demonstration mit `--relay` ohne `--check` starten, `dm 2 3 Mesh_Test`, danach `traceroute 2 3` senden und nach der Übertragung `plot` aufrufen.

## Tests ohne Docker

```powershell
& $python -m pip install pytest
& $python -X utf8 -m pytest simulator -q
```

[Topologie und Funkformat](../../docs/mesh-netzwerk.md) · [MES-39](https://topocheckdiplomarbeit.atlassian.net/browse/MES-39)
