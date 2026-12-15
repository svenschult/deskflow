# DeskFlow – Bekannte Fehler

<a id="df-001"></a>
## DF-001 – Darstellungsfehler im dunklen Modus

| Merkmal | Stand |
| --- | --- |
| Betroffene Version | 0.2.0 |
| Priorität | Niedrig |
| Status | Offen |
| Auswirkung | Optischer Darstellungsfehler |
| Geplante Behebung | Version 0.3.0 |

Im dunklen Modus bleibt unterhalb der Navigationsschaltflächen eine helle Hintergrundfläche sichtbar. Der [Screenshot der Übersicht](docs/uebersicht-dunkel.png) zeigt den Fehler oberhalb der Einstellungen. Die technische Ursache ist noch ungeklärt.

<a id="df-002"></a>
## DF-002 – Verbliebene temporäre Demo-Datenbank

| Merkmal | Stand |
| --- | --- |
| Auftreten | Lokale Screenshot-Erstellung für 0.2.0 |
| Priorität | Niedrig |
| Status | Bereinigung ausstehend |

Nach dem fehlgeschlagenen [Screenshot-Versuch](LEARNINGJOURNEY.md) blieb eine temporäre SQLite-Datenbank mit fiktiven Daten zurück. Windows meldete beim Löschen eine Dateisperre. Die Datei ist von Git ausgeschlossen und wurde nicht veröffentlicht.

Vor der Bereinigung die Herkunft der Datei und den vollständigen Pfad zum temporären Aufnahmeverzeichnis prüfen. Nur die eindeutig identifizierte Demo-Datenbank nach Freigabe der Datei entfernen. Produktive Daten dürfen weder verändert noch gelöscht werden. Bei unklarer Zuordnung die Bereinigung abbrechen.
