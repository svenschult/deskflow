# Bekannte Fehler und Einschränkungen

## Aktuelle Einschränkungen

Bei unterbrochener Verbindung kann das Backend eine Sperrung lokal durchführen, ohne den Server zu erreichen. Die serverseitige Freigabe endet spätestens mit ihrem Zeitlimit. Längeres Lesen ohne Verwaltungsanfrage zählt als Inaktivität. Nicht gespeicherte Eingaben können beim Sperren verloren gehen.

| Bereich | Stand | Nächste Prüfung |
| --- | --- | --- |
| Serverbetrieb | Der Umfang ist auf Konten, Rollen, Konfiguration und Sicherheitsereignisse beschränkt. | Fachrechte vor jeder zukünftigen Objektfreigabe mit realen Zuordnungen testen. |
| Verbindungsabbruch | Ein nicht zugestellter Widerruf kann die Sitzung bis zum Ablauf auf dem Server gültig lassen. | Vor einem Pilotbetrieb zusätzliche Sitzungsverwaltung und Wiederverbindung prüfen. |
| Betrieb | Der automatische Wiederanlauf wurde geprüft. UFW war bei der Einrichtung inaktiv. | Weitere Serverhärtung und automatische Zertifikatserneuerung planen. |
| Containeraktualisierung | Der erste Build für 0.3.0 enthielt trotz erfolgreicher Statusantwort den alten Paketstand. | [Versionskontrolle und Abhilfe](docs/DEPLOYMENT.md) bei jeder Aktualisierung anwenden. |
| Testwerkzeug | Starlette meldet beim TestClient eine Abkündigung der HTTPX-Integration. | Testtransport vor einer Umstellung der Abhängigkeiten prüfen. |

<a id="df-001"></a>
## DF-001: Helle Fläche in der dunklen Navigation

| Merkmal | Wert |
| --- | --- |
| Betroffen | 0.2.0 |
| Priorität | Niedrig |
| Auswirkung | Optische Abweichung unterhalb der Navigationsschaltflächen |
| Status | In 0.3.0 behoben |

Das automatisch gefüllte Inhaltswidget behielt die helle Standardfarbe. Eine explizite Regel im zentralen Designsystem legt die Oberflächenfarbe für Inhalt und sichtbaren Ausschnitt fest. Geprüft wurden beide Farbschemata, beide Leistenbreiten und unterschiedliche Fensterhöhen. Die [aktuelle Aufnahme](docs/uebersicht-dunkel.png) zeigt das Ergebnis.

<a id="df-002"></a>
## DF-002: Verbliebene temporäre Demo-Datenbank

| Merkmal | Wert |
| --- | --- |
| Betroffen | Lokale Screenshot-Erstellung für 0.2.0 |
| Priorität | Niedrig |
| Status | Lokale Bereinigung abgeschlossen, ursprünglicher Sperrinhaber unbekannt |

Die isolierte Datei enthielt nur die Demo-Einstellung. Keine Fachtabelle enthielt Einträge. Es gab keine SQLite-Begleitdateien. Nach ausdrücklicher Freigabe und erneuter Prüfung auf exklusiven Zugriff wurde nur die identifizierte Datei entfernt und ihr Fehlen geprüft. Produktive Daten blieben unverändert. Der [technische Bericht](LEARNINGJOURNEY.md) beschreibt die Grenzen der Ursachenanalyse.

<a id="df-003"></a>
## DF-003: Rückkehr aus dem Backend

| Merkmal | Wert |
| --- | --- |
| Betroffen | 0.3.0 vor Freigabe, Fensterverwaltung unter Windows |
| Priorität | Hoch |
| Auswirkung | Der persönliche Arbeitsbereich konnte hinter dem Backend oder minimiert bleiben. |
| Status | In 0.3.0 behoben und unter Windows geprüft |

Der Rückweg aktiviert die bestehende Ansicht und widerruft die administrative Freigabe. Bei fehlender Verbindung bleibt die oben genannte Einschränkung zum Widerruf bestehen.
