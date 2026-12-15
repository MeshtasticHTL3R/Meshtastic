# H03 · Testprotokoll vom 15.12.2026

Python 3.12.10, Meshtasticator 17ceb82, Windows. [Testanleitung](README.md)

| Prüfung | Ergebnis |
| --- | --- |
| H03 und H05 mit pytest | 33 bestanden, davon 7 H03, zwei Warnungen aus Protobuf |
| Node-Zuordnung und JSON-Rundlauf für drei Räume | Bestanden |
| Empfangsfilter mit simulierten Ereignissen | Bestanden |
| Direkte Erreichbarkeit und Relay-Modell mit Meshtasticator | Bestanden |
| Docker-Engine und H02-Start | Blockiert durch deaktivierten Hypervisor beim Windows-Start |
| Vier Firmware-IDs und sechs Übertragungen | Offen |
| Relay in beiden Richtungen mit Paketnachweis | Offen |
| Beenden, erneuter Start und Screenshots | Offen |

Nach dem Neustart zuerst den H02-Start prüfen, dann beide H03-Läufe ausführen. Für jeden Lauf Datum, Exitcode und RX-Zeilen dokumentieren. Beim Relay-Lauf zusätzlich die Senderfolge sichern.
