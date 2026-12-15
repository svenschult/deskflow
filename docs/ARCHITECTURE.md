# Architektur

## Einzelplatzbetrieb seit Version 0.2.0

```text
             app.py
                │
             window.py ─── Ansichten und Dialoge
                │
         database_job.py
                │
           database.py ─── migrations.py
                │
              SQLite
```

`app.py` initialisiert Qt. `window.py` koordiniert Navigation und Datenaktualisierung. `overview.py`, `views.py` und `planner.py` enthalten Ansichten und Dialoge. `theme.py`, `icons.py`, `motion.py` und `components.py` bündeln Designwerte, SVG-Symbole, Übergänge und Bedienelemente. `demo.py` liefert die fiktiven Einträge im Demonstrationsmodus.

`models.py` beschreibt die elf Datensatztypen. Externe IDs für Profile, E-Mails, Termine und Aufgaben sind nach Anbieter, Konto und Sammlung getrennt. `database.py` verwaltet SQLite-Verbindungen, parametrisierte Abfragen, Fremdschlüssel und Transaktionen. `migrations.py` enthält die fortlaufenden Schemaänderungen. `database_job.py` führt Datenbankoperationen im Qt-Threadpool aus und gibt Ergebnisse per Signal an das Fenster zurück.

Die elf Tabellen umfassen Profile, Einstellungen, E-Mails, Termine, Aufgaben, Kunden, Kontakte, Tickets, interne Notizen, Benachrichtigungen und Synchronisationsstatus. Das Schema bereitet spätere Module vor. Die sechs zusätzlichen Navigationsziele verwenden die vorhandene Platzhalteransicht und benötigen keine Migration.

## Mehrbenutzerbetrieb im Entwicklungsstand

```text
app.py
  |-- MainWindow   -> DatabaseJob -> SQLite
  |-- RemoteWindow -> Dispatcher  -> Client -> HTTPS /api/v1
                                                 |
                                         FastAPI / Pydantic
                                                 |
                                     Sitzungs- und Rechteprüfung
                                                 |
                                       SQLAlchemy / Psycopg
                                                 |
                                             PostgreSQL
```

Der Startcode liest den Modus aus QSettings. Er erstellt jeweils nur einen der beiden Datenpfade. Beim Wechsel wird das bisherige Fenster geschlossen und der Qt-Threadpool vor dem nächsten Fenster abgewartet. Die Darstellungseinstellungen bleiben erhalten. Es gibt keinen Abgleich zwischen lokalen Datensätzen und Serverkonten.

`connection.py` führt Anfragen im Threadpool aus. `client.py` kapselt Adressprüfung, HTTP, Anmeldespeicher und Fehlermeldungen. `remote.py` steuert das Serverfenster, `account_views.py` enthält die Verwaltungsansichten. Ein Aufruf kann gleichzeitig je Dispatcher laufen. Der Verbindungsstatus wird bei Anfragen und im Leerlauf ungefähr alle 30 Sekunden aktualisiert.

Auf dem Server validiert `forms.py` Eingaben. `api.py` verbindet Endpunkte mit Transaktionen. `security.py` verwaltet Passwortprüfung, Drosselung, Sitzungen, Ereignisse und Rollen. `db.py` erstellt den Verbindungspool. `schema_v1.py` beschreibt die erste Schemaversion. Die lokale Migrationsfolge bleibt getrennt.

## Oberfläche und Backend

`brand.py` lädt die unveränderte PNG-Vorlage und skalierte Ressourcen aus `resources`. Das Windows-Symbol enthält acht Größen. Transparente Rahmen, Lichtreflexe und Verläufe simulieren Glas ohne plattformabhängige Hintergrundunschärfe. `navigation.py` reserviert bei automatischem Ausklappen nur die Symbolbreite und animiert die darüberliegende Leiste und Beschriftung. Die Arbeitsfläche behält ihre Geometrie.

`remote.py` verwaltet die persönliche Sitzung. `backend.py` öffnet ein eigenes Fenster mit einem abgeleiteten Client. Nur dieser sendet den zusätzlichen Header `X-DeskFlow-Backend`. Die Kacheln verwenden die vom Server gelieferten Rechte. `server/backend.py` prüft die Freigabe für Verwaltungszugriffe auf Konten, Rollen, Servereinstellungen und Protokolle.

## Lokale Serverbereitstellung

Im [Ubuntu-Labor](DEPLOYMENT.md) verbindet sich HTTPX über die VirtualBox-NAT-Weiterleitung mit Nginx. Dieser terminiert HTTPS und baut eine zweite TLS-Verbindung zum internen Namen `api` auf. Uvicorn läuft als UID 10001. Psycopg prüft das PostgreSQL-Zertifikat für `db` mit `verify-full`. Nur der Proxy hat Zugang zum Eingangsnetz. API und PostgreSQL verwenden ein internes Compose-Netz ohne veröffentlichte Ports.

Ein separater Migrationscontainer startet Alembic mit der Eigentümerrolle. Die Anwendungsrolle erhält Datenzugriff und Sequenznutzung ohne Schemaerstellung und ohne Zugriff auf die Alembic-Versionstabelle. Die Verwaltungswerkzeuge für Sicherungen verwenden den lokalen PostgreSQL-Socket im Datenbankcontainer.

## REST-Schnittstelle

Alle Pfade beginnen mit `/api/v1`. Geschützte Aufrufe verwenden das Schema `Authorization: Bearer`. JSON-Antworten sollen nicht zwischengespeichert werden.

| Methode und Pfad | Inhalt und Zugriff |
| --- | --- |
| GET /status | Öffentliche Datenbankprobe mit knapper Statusantwort |
| POST /login | Benutzername und Passwort gegen Sitzungstoken tauschen |
| POST /logout | Aktuelle Sitzung widerrufen |
| GET, PUT /me | Eigenes Konto abrufen oder Anzeigename und optionale E-Mail-Adresse ändern |
| PUT /password | Aktuelles Passwort prüfen und neues Passwort setzen |
| POST /backend/setup | Persönliches Passwort bestätigen und erstmals Administratorpasswort setzen |
| POST /backend/login | Mit dem Administratorpasswort eine neue Freigabe erhalten |
| PUT /backend/password | Mit Freigabe und bisherigem Administratorpasswort wechseln |
| POST /backend/lock | Die aktuelle Freigabe widerrufen |
| POST /users/{id}/revoke | Sitzungen des Zielkontos widerrufen |
| GET /users | Konten mit optionalen Parametern `q`, `role` und `active` filtern |
| POST /users | Benutzername, Anzeigename, E-Mail, Rollenliste, Aktivstatus und Erstpasswort speichern |
| PUT /users/{id} | Kontodaten und Rollen einschließlich Aktivstatus ersetzen |
| PUT /users/{id}/reset | Vorläufiges Passwort für ein anderes Konto festlegen |
| GET /roles | Rollenkatalog, Grundrechte und geschützte Rechte lesen |
| PUT /roles/{name} | Änderbare Rechte einer Fachrolle ersetzen |
| GET, PUT /settings | Anzeigename des Servers und Sitzungsdauer verwalten |
| GET /audit | Letzte 100 Sicherheitsereignisse lesen |

Die Verwaltungsendpunkte ab `/users` setzen die jeweilige Systemberechtigung voraus. 401 kennzeichnet eine fehlende oder ungültige Sitzung, 403 eine verweigerte Aktion, 409 einen Zustandskonflikt, 422 ungültige Eingaben und 503 eine nicht verfügbare Datenbank. Schreiboperationen werden nach einem Verbindungsabbruch nicht automatisch wiederholt.

## Datenmodell und Erweiterung

Die Tabellen `accounts`, `membership` und `roles` bilden eine Mehrfachzuordnung. `sessions` bindet jede Sitzung an ein Konto. `attempts`, `audit` und `system_settings` speichern Anmeldegrenzen, Ereignisse und Serveroptionen. Die erste Alembic-Revision legt diese Tabellen und fünf Standardrollen an. Weitere Revisionen müssen bestehende Daten erhalten. Eine Rücknahme der ersten Revision durch Tabellenlöschung ist gesperrt.

Die folgenden Beziehungen sind Entwurfsentscheidungen für spätere Migrationen. Es existieren dafür noch keine produktiven Endpunkte.

| Bereich | Geplante Zuordnungen und Grenzen |
| --- | --- |
| Mitarbeiter und Teams | Eigenständige Profile mit Konto-ID, Personalnummer, Abteilung und privaten Einstellungen. Mehrfachmitgliedschaften mit Leitung und befristeter Vertretung. |
| Zeit | Buchungen, Pausen, Sollzeiten, Abwesenheiten, Freigaben und Änderungsverlauf pro Profil. Separate Zuständigkeiten für die Zeitverwaltung. |
| Kalender | Eigentümer, zugeordnete Teams oder Projekte und Teilnehmer pro Termin. Sichtbarkeit, Änderungen und Benachrichtigungen getrennt speichern. |
| Projekte | Mitgliedschaften, Leitung, Aufgaben, Fortschritt, Meilensteine, Dateirechte und unveränderliche Dokumentversionen. Direkte und indirekte Zugriffe beim Ausscheiden sperren. |
| Messenger | Gespräch, Teilnehmer, Nachrichten, Lesestände und Anhänge. WebSocket-Zustellungen erneut autorisieren. Verpasste Ereignisse anhand bestätigter IDs nachladen. |
| Google | Anbieter, internes Konto, externes Konto und Sammlung gemeinsam adressieren. OAuth-Freigaben pro Benutzer trennen. |

Die vollständigen fachlichen Anforderungen stehen im [Projektplan](project_plan.md).
