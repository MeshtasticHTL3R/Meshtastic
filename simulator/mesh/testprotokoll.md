# H03 · Testprotokoll vom 15.12.2026

Python 3.12.10, Meshtasticator 17ceb82, Windows. [Testanleitung](README.md)

| Prüfung | Ergebnis |
| --- | --- |
| H03 und H05 mit pytest | 33 bestanden, davon 7 H03, zwei Warnungen aus Protobuf |
| Node-Zuordnung und JSON-Rundlauf für drei Räume | Bestanden |
| Empfangsfilter mit simulierten Ereignissen | Bestanden |
| Direkte Erreichbarkeit und Relay-Modell mit Meshtasticator | Bestanden |
| Docker-Engine 29.10.2 und H02-Start | Bestanden, Node 0 als PORTDUINO erkannt |
| Vier Firmware-IDs und sechs Übertragungen | Bestanden, Firmware 2.7.26.54e0d8d |
| Relay in beiden Richtungen mit Paketnachweis | Bestanden |
| Beenden und erneuter Start | Bestanden, nach dem Relay-Lauf kein Meshtastic-Container mehr aktiv |

## Live-Test am 15.12.2026

Nach dem Windows-Neustart lief der Hypervisor. Zwei erste Direktläufe mit Abständen von 30 bis 80 m endeten beim Versand von Node 1 mit einem Timeout. Die Firmware protokollierte sehr lange Sendeverzögerungen. Mit 900 m Abstand zum mittleren Knoten funktionierte der vollständige Test. Diese Modellabstände sind keine realen Raummaße.

### Direktbetrieb · Exitcode 0

[Bericht mit RX-Zeilen und pytest-Ergebnis](nachweise/standard.png)

| Raum | Paket-ID zum Gateway | Paket-ID der Antwort |
| --- | --- | --- |
| raum-1 | 2716030649 | 3923201597 |
| raum-2 | 1581736687 | 3920040510 |
| raum-3 | 1814225437 | 2430826047 |

### Relay · Exitcode 0

[Bericht mit Senderfolgen und Firmware-Auszug](nachweise/relay.png)

Node 2 erreichte Node 3 nur über Node 1. Paket 471698285 nahm den Weg 2 → 1 → 3. Die Antwort 2295357522 nahm den Weg 3 → 1 → 2. Die Screenshots zeigen die aufbereiteten Ausgaben der Testläufe.
