# DeskFlow

DeskFlow ist ein privates IT-Portfolio-Projekt zur Organisation von Aufgaben und Terminen sowie zur Vorbereitung eines gemeinsamen Helpdesks. Die deutschsprachige Windows-Anwendung verbindet eine lokale Desktop-Oberfläche mit einem optionalen Server für Konten- und Rechteverwaltung.

Das Projekt dient dazu, Kenntnisse in Python, Datenbanken, REST-Schnittstellen, IT-Administration und Anwendungsbereitstellung praktisch zu vertiefen. Im Vordergrund stehen nachvollziehbare Arbeitsabläufe, technische Dokumentation und der Betrieb in einer eigenen Testumgebung.

![DeskFlow](src/deskflow/resources/deskflow-logo-128.png)

## Aktueller Entwicklungsstand

DeskFlow 0.3.0 ist eine Vorabversion für Entwicklung und Tests mit fiktiven Daten. Sie umfasst den lokalen Einzelplatz und den optionalen Mehrbenutzerbetrieb. Eine Freigabe für den produktiven Unternehmenseinsatz steht aus.

## Implementierte Funktionen

| Bereich | Umfang |
| --- | --- |
| Einzelplatz | Aufgaben mit optionaler Fälligkeit anlegen, ändern, abschließen und löschen. Termine mit Beginn und Ende verwalten. |
| Übersicht | Lokale Termine, offene und überfällige Aufgaben sowie Kennzahlen aus lokalen E-Mail- und Ticketdatensätzen anzeigen. Suche und Schnellzugriffe öffnen die zugehörigen Bereiche. |
| Darstellung | Heller und dunkler Modus, abschaltbare Animationen, gespeicherte Fenstergröße und Glasflächen mit automatischer, kompakter oder angehefteter Navigation. Im lokalen Demonstrationsmodus stehen fiktive Beispiele bereit. |
| Verbindung | Betriebsart und Serveradresse auswählen, Erreichbarkeit testen, anmelden und abmelden. |
| Serverkonto | Eigenes Profil und Passwort ändern. Der Server prüft Sitzungen und Rollen. |
| Administration | Eigenes Backend-Fenster mit zusätzlichem persönlichen Administratorpasswort und zeitlich begrenzter Freigabe. Sitzungen widerrufen, Konten suchen, filtern, anlegen, bearbeiten, sperren und reaktivieren. Passwörter zurücksetzen, Rollen zuweisen, vorbereitete Rechte konfigurieren, Sitzungsdauer festlegen und Sicherheitsereignisse einsehen. |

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

Die [Installationsanleitung](docs/INSTALLATION.md) beschreibt PostgreSQL, Migrationen, die erste Anmeldung und den Serverstart.

## Dokumentation

- [Benutzerhandbuch](docs/USER_MANUAL.md)
- [Architektur und API](docs/ARCHITECTURE.md)
- [Sicherheitskonzept](docs/SECURITY.md)
- [Änderungsprotokoll](CHANGELOG.md)
- [Technische Erkenntnisse](LEARNINGJOURNEY.md)
- [Bekannte Fehler und Einschränkungen](KNOWN_ISSUES.md)

## Qualitätssicherung

Pytest prüft Desktop und Server. Ein gesonderter Prüflauf startet einen temporären PostgreSQL-Cluster und Uvicorn. Ruff prüft Code und Formatierung. Die [Testdokumentation](docs/TESTING.md) trennt simulierte und echte Integrationsprüfungen.

## Entwicklungsfahrplan

Der Server läuft im [lokalen Ubuntu-Labor](docs/DEPLOYMENT.md). Die TLS-Verbindung des Windows-Clients und die Wiederherstellung mit Testdaten wurden geprüft. Der [Projektplan](docs/project_plan.md) beschreibt die ausstehenden Betriebsprüfungen und späteren Versionsziele.

## Sicherheit und Datenschutz

Serverkonten und lokale Daten bleiben getrennt. Externe Serveradressen erfordern HTTPS. Zugangsdaten, Datenbanken und persönliche Inhalte gehören nicht in die Versionsverwaltung. Eine unabhängige Sicherheits- oder Datenschutzprüfung steht aus.

## Urheberrecht und Nutzungshinweise

Für die Weiterverwendung des Quellcodes von DeskFlow wird derzeit keine Lizenz erteilt.

## Autor

[svenschult](https://github.com/svenschult)
