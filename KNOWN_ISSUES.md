# Bekannte Fehler und Einschränkungen

## Aktuelle Einschränkungen

Bei unterbrochener Verbindung kann das Backend eine Sperrung lokal durchführen, ohne den Server zu erreichen. Die serverseitige Freigabe endet spätestens mit ihrem Zeitlimit. Längeres Lesen ohne Verwaltungsanfrage zählt als Inaktivität. Nicht gespeicherte Eingaben können beim Sperren verloren gehen.

| Bereich | Stand | Nächste Prüfung |
| --- | --- | --- |
| Serverbetrieb | Der Umfang ist auf Konten, Rollen, Konfiguration und Sicherheitsereignisse beschränkt. | Fachrechte vor jeder zukünftigen Objektfreigabe mit realen Zuordnungen testen. |
| Verbindungsabbruch | Ein nicht zugestellter Widerruf kann die Sitzung bis zum Ablauf auf dem Server gültig lassen. | Vor einem Pilotbetrieb zusätzliche Sitzungsverwaltung und Wiederverbindung prüfen. |
| Betrieb | Compose und Linux wurden nicht ausgeführt. Zertifikatsprüfung und Windows-Anmeldespeicher wurden getrennt getestet. | Den gesamten Ablauf auf einer isolierten Zielumgebung prüfen. |
| Testwerkzeug | Starlette meldet beim TestClient eine Abkündigung der HTTPX-Integration. | Testtransport vor einer Umstellung der Abhängigkeiten prüfen. |

<a id="df-001"></a>
## DF-001: Helle Fläche in der dunklen Navigation

| Merkmal | Wert |
| --- | --- |
| Betroffen | 0.2.0 |
| Priorität | Niedrig |
| Auswirkung | Optische Abweichung unterhalb der Navigationsschaltflächen |
| Status | Im Entwicklungsstand für 0.3.0 behoben |

Das automatisch gefüllte Inhaltswidget behielt die helle Standardfarbe. Eine explizite Regel im zentralen Designsystem legt die Oberflächenfarbe für Inhalt und sichtbaren Ausschnitt fest. Geprüft wurden beide Farbschemata, beide Leistenbreiten und unterschiedliche Fensterhöhen. Die [aktuelle Aufnahme](docs/uebersicht-dunkel.png) zeigt das Ergebnis.

<a id="df-002"></a>
## DF-002: Verbliebene temporäre Demo-Datenbank

| Merkmal | Wert |
| --- | --- |
| Betroffen | Lokale Screenshot-Erstellung für 0.2.0 |
| Priorität | Niedrig |
| Status | Lokale Bereinigung abgeschlossen, ursprünglicher Sperrinhaber unbekannt |

Die isolierte Datei enthielt nur die Demo-Einstellung. Keine Fachtabelle enthielt Einträge. Es gab keine SQLite-Begleitdateien. Nach ausdrücklicher Freigabe und erneuter Prüfung auf exklusiven Zugriff wurde nur die identifizierte Datei entfernt und ihr Fehlen geprüft. Produktive Daten blieben unverändert. Der [technische Bericht](LEARNINGJOURNEY.md) beschreibt die Grenzen der Ursachenanalyse.
