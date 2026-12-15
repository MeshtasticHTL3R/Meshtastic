# H03 · Virtuelles LoRa-Mesh

Die [Zuordnung](../simulator/mesh/nodes.json) verbindet die Simulator-Indizes mit den Geräte-IDs aus H05. Die Rolle Gateway bezeichnet die Aufgabe im Projekt. Node 3 empfängt Direktnachrichten über die simulierte Firmware. Der HTTP-Adapter aus dem [Architekturentwurf](architektur.md) gehört zum späteren Datenfluss.

| Index | ID | Aufgabe |
| --- | --- | --- |
| 0 | !00000010 | raum-1 |
| 1 | !00000011 | raum-2 |
| 2 | !00000012 | raum-3 |
| 3 | !00000013 | Gateway |

Im Standardmodell erreichen sich alle Geräte direkt. Im Relay-Modell stehen die äußeren Geräte jeweils 70 % der berechneten Reichweite links und rechts von Node 1. Node 0 steht 84 % der Reichweite darüber. Das ergibt folgende direkte Verbindungen.

```mermaid
graph LR
    A[Raum 1] <--> B[Raum 2]
    C[Raum 3] <--> B
    B <--> G[Gateway]
```

## Funkformat v1

Beispiel einer H05-Messung als Textpaket mit Version, UTC-Messzeit, CO₂ in ppm, Temperatur in °C, relativer Feuchte in Prozent und Fensterzustand als Boolean.

```json
{"v":1,"t":"2026-11-24T15:45:19Z","c":640,"temp":21.2,"h":44.6,"w":false}
```

Der Test prüft die empfangende TCP-Schnittstelle, Absender, Ziel, Paket-ID und Text. Er ordnet die bestätigte Quelle einem Raum zu, rekonstruiert die Messungs-ID mit H05 aus Node-ID und Messzeit und vergleicht alle Felder mit dem Original. Der Relay-Test prüft zusätzlich die Weiterleitung desselben Pakets durch Node 1.

[Anleitung](../simulator/mesh/README.md) · [Teststand](../simulator/mesh/testprotokoll.md)
