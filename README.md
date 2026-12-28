# DeskFlow

DeskFlow ist ein privates IT-Portfolio-Projekt zur Organisation von Aufgaben und Terminen sowie zur Vorbereitung eines gemeinsamen Helpdesks. Die deutschsprachige Windows-Anwendung verbindet eine lokale Desktop-Oberfläche mit einem optionalen Server für Konten- und Rechteverwaltung.

Das Projekt dient dazu, Kenntnisse in Python, Datenbanken, REST-Schnittstellen, IT-Administration und Anwendungsbereitstellung praktisch zu vertiefen. Im Vordergrund stehen nachvollziehbare Arbeitsabläufe, technische Dokumentation und der Betrieb in einer eigenen Testumgebung.

![DeskFlow](src/deskflow/resources/deskflow-logo-128.png)

## Aktueller Entwicklungsstand

**DeskFlow v0.4.0-dev.1 ist nicht für den Produktivbetrieb freigegeben.** Die [Entwicklungsversion](docs/RELEASE_VORBEREITUNG.md) (Python-Paket `0.4.0.dev1`) ist ausschließlich für Entwicklung und Tests mit fiktiven Daten vorgesehen. Sie umfasst den lokalen Einzelplatz und den optionalen Mehrbenutzerbetrieb.

Die [Datenschutzmatrix](docs/DATENSCHUTZMATRIX.md) beschreibt lokale und serverseitige Daten, Zugriffsrechte und offene Betreiberentscheidungen.

## Implementierte Funktionen

| Bereich | Umfang |
| --- | --- |
| Einzelplatz | Aufgaben mit optionaler Fälligkeit anlegen, ändern, abschließen, löschen und nach Status filtern. Termine mit Beginn und Ende verwalten und nach Zeitraum filtern. |
| Übersicht | Lokale Termine, offene und überfällige Aufgaben sowie Kennzahlen aus lokalen E-Mail- und Ticketdatensätzen anzeigen. Suche und Schnellzugriffe öffnen die zugehörigen Bereiche. |
| Darstellung | Heller und dunkler Modus, abschaltbare Animationen, gespeicherte Fenstergröße und Glasflächen mit automatischer, kompakter oder angehefteter Navigation. Im lokalen Demonstrationsmodus stehen fiktive Beispiele bereit. |
| Verbindung | Betriebsart und Serveradresse auswählen, Erreichbarkeit testen, anmelden und abmelden. |
| Serverkonto | Eigenes Profil und Passwort ändern. Der Server prüft Sitzungen und Rollen. |
| Administration | Eigenes Backend-Fenster mit zusätzlichem persönlichen Administratorpasswort und zeitlich begrenzter Freigabe. Sitzungen widerrufen, Konten suchen, filtern, anlegen, bearbeiten, sperren und reaktivieren. Passwörter zurücksetzen, Rollen zuweisen, vorbereitete Rechte konfigurieren, Sitzungsdauer festlegen und Sicherheitsereignisse einsehen. |

Der lokale Kalender startet mit **Alle**. **Heute** zeigt jeden Termin, der ganz oder teilweise auf den heutigen Tag fällt, auch über Mitternacht. **Vergangen** umfasst Termine, die spätestens heute um 00:00 Uhr endeten. **Zukünftig** beginnt morgen um 00:00 Uhr. Die Auswahl bleibt beim Bearbeiten erhalten. Ein verschobener Termin kann daher aus der Liste verschwinden. Die Übersicht zählt unabhängig vom Filter.

## Geplante Funktionen (noch nicht verfügbar)

Die zentralen Fachmodule sind Platzhalter. Lokale Aufgaben und Termine werden nicht synchronisiert. Die Bereiche Mitarbeiter, Teams, Zeiterfassung, Messenger, Projekte und Dokumente sind für spätere Versionen vorgesehen. Gleiches gilt für die vollständige Bearbeitung von Tickets, Kontakten und Kunden, die Wissensdatenbank, Auswertungen und Google-Dienste.

## Technische Architektur

Der Desktop startet je nach Einstellung das lokale Fenster oder die Serveranmeldung. Der lokale Datenpfad nutzt SQLite. Das Serverfenster kommuniziert über die REST-Schnittstelle mit FastAPI. Nur der Server greift auf PostgreSQL zu. Der Verlust der Verbindung löst keinen Wechsel zum Einzelplatz aus.

| Verzeichnis | Inhalt |
| --- | --- |
| `src/deskflow/` | PySide6-Oberfläche, lokaler Datenzugriff, HTTP-Client und Berechtigungskatalog |
| `src/deskflow/server/` | API, Eingabeprüfung, Authentifizierung und zentrale Tabellen |
| `server_migrations/` | Alembic-Migrationen für PostgreSQL |
| `tests/` und `tools/` | Automatisierte Tests, PostgreSQL-Prüflauf und Screenshot-Erstellung |
| `docs/` | Technische Dokumentation, Anleitungen und Abbildungen |

## Verwendete Technologien

Python 3.13, PySide6 und SQLite bilden den Einzelplatz. HTTPX und keyring verbinden das Windows-Programm mit dem Server. FastAPI, Uvicorn, SQLAlchemy, Psycopg, Alembic und Argon2id bilden die Serverbasis. Docker Compose ist für eine lokale PostgreSQL-Instanz optional.

## Screenshots

![Lokale Übersicht mit fiktiven Daten](docs/uebersicht.png)

| Ansicht | Abbildung |
| --- | --- |
| Darstellung | [Dunkler Modus](docs/uebersicht-dunkel.png) |
| Verbindung | [Betriebsart](docs/betriebsart.png), [Serveradresse](docs/server.png), [Anmeldung](docs/anmeldung.png) |
| Navigation | [Kompakt](docs/navigation-kompakt.png), [Persönliche Einstellungen](docs/einstellungen.png) |
| Backend | [Freigabe](docs/backend-anmeldung.png), [Kacheln hell](docs/backend.png), [Kacheln dunkel](docs/backend-dunkel.png) |
| Administration | [Benutzerverwaltung](docs/benutzer.png), [Rollen und Rechte](docs/rollen.png), [Serververwaltung](docs/serververwaltung.png) |

Die Aufnahmen zeigen die Anwendung mit isolierten Demodaten und simulierten Serverantworten.

## Installation und Programmstart

In PowerShell im Projektverzeichnis ausführen. Für den Einzelplatz genügt die folgende Installation.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m deskflow
```

Bei mehreren Worktrees kann dieselbe Versionsnummer zu unterschiedlichen Quellständen gehören. Vor dem Start [Paketpfad und Interpreter prüfen](docs/INSTALLATION.md#paket-und-startverzeichnis-prüfen).

Die [Installationsanleitung](docs/INSTALLATION.md) beschreibt PostgreSQL, Migrationen, die erste Anmeldung und den Serverstart.

## Dokumentation

- [Benutzerhandbuch](docs/USER_MANUAL.md)
- [Architektur und API](docs/ARCHITECTURE.md)
- [Sicherheitskonzept](docs/SECURITY.md)
- [Verschlüsselte Komplettsicherung und Wiederherstellung](docs/SICHERUNGSKONZEPT.md) (Konzept)
- [Inventar- und Manifestprüfung](docs/SICHERUNGSKONZEPT.md#p02b-im-isolierten-versuch) (isolierter Prototyp für synthetische Daten, keine Sicherungsfunktion)
- [Änderungsprotokoll](CHANGELOG.md)
- [Technische Erkenntnisse](LEARNINGJOURNEY.md)
- [Bekannte Fehler und Einschränkungen](KNOWN_ISSUES.md)

## Qualitätssicherung

Pytest prüft Desktop und Server. Ein gesonderter Prüflauf startet einen temporären PostgreSQL-Cluster und Uvicorn. Ruff prüft Code und Formatierung. Die [Testdokumentation](docs/TESTING.md) trennt simulierte und echte Integrationsprüfungen.

## Planung und Freigabe

Die [Entwicklungsroadmap](docs/ENTWICKLUNGSROADMAP.md) ist die zentrale Quelle für Prioritäten und Abnahmekriterien. Der [Projektplan](docs/project_plan.md) beschreibt die fachlichen Anforderungen. Die Android-Begleitapp ist als späterer, auf freigegebene Aufträge begrenzter Dienst geplant. Der PC bleibt das Hauptsystem.

Die [Laborbeschreibung](docs/DEPLOYMENT.md) dokumentiert frühere Versuche mit HTTPS und Wiederherstellung. Für den aktuellen Entwicklungsstand stehen unter anderem die Prüfung auf einem frischen Windows-System, der Betrieb mit PostgreSQL und TLS sowie eine verschlüsselte Komplettsicherung mit getrennter Wiederherstellung aus.

## Sitzungen und ungespeicherte Änderungen

Im aktuellen Entwicklungsstand bricht DeskFlow die Anmeldung ab, wenn der Windows-Anmeldespeicher das Sitzungstoken nicht speichern kann oder es beim ersten Lesen nicht unverändert zurückgibt. Die Anwendung versucht sofort, die neue Serversitzung zu widerrufen. Bei der Abmeldung sperrt sie den lokalen Zugriff auch dann, wenn der Speichereintrag erhalten bleibt.

Fehlt das Sitzungstoken später bei einer geschützten Anfrage oder lässt es sich nicht lesen, sperrt DeskFlow den Arbeitsbereich und die Verwaltung. Ohne Token kann der Client den Serverwiderruf nicht anfordern.

Bei geänderten Rollenrechten oder Servereinstellungen fragt DeskFlow vor dem freiwilligen Verlassen des Backends nach. Auch beim direkten Rollenwechsel bleibt die bisherige Rolle bis zur Entscheidung ausgewählt. „Abbrechen“ erhält den Entwurf. „Verwerfen“ zeigt die Rechte der gewählten Zielrolle ohne Speicherung an. „Sperren“, Abmelden, Zeitablauf und erkannter Zugriffsverlust schließen die Verwaltung sofort. Ungespeicherte Änderungen gehen dabei verloren.

Bei einer Zeitüberschreitung lässt sich die Verbindung über „Verbindung testen“ erneut prüfen. Auch bei einem Serverfehler oder einer unlesbaren Antwort kann das Ergebnis einer Änderung offenbleiben. Erscheint nach einer Änderung „Ausgang unklar“, kann der Server die Änderung bereits übernommen haben. Nach der erneuten Anmeldung oder Backend-Freigabe zuerst den aktuellen Stand prüfen. DeskFlow wiederholt die Änderung nicht automatisch.

Ein Hinweis auf einen unbestätigten Widerruf bedeutet, dass die Sitzung auf dem Server noch gültig sein kann. Bei ausstehender Bereinigung vor dem Schließen den Anmeldespeicher prüfen und die Anmeldung im selben Fenster erneut versuchen. Nach einem Neustart kann ein zurückgebliebener Eintrag eine manuelle Bereinigung erfordern. DeskFlow verwendet ihn bei einer neuen Anmeldung nicht wieder.

## Sicherheit und Datenschutz

Serverkonten und lokale Daten bleiben getrennt. Externe Serveradressen erfordern HTTPS. Zugangsdaten, Datenbanken und persönliche Inhalte gehören nicht in die Versionsverwaltung. Eine unabhängige Sicherheits- oder Datenschutzprüfung steht aus.

## Urheberrecht und Nutzungshinweise

Für die Weiterverwendung des Quellcodes von DeskFlow wird derzeit keine Lizenz erteilt.

## Autor

[svenschult](https://github.com/svenschult)
