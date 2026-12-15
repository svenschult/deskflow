# Tests und Codequalität

## Lokaler Prüflauf

Im Projektverzeichnis mit Python 3.13 ausführen. Die Serverabhängigkeiten sind für die API-Tests erforderlich.

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[server,dev]"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m pip check
git diff --check
```

Der Ausgangsstand enthielt 48 erfolgreiche Tests. Die aktuelle Suite enthält 59 Tests. Ohne `DESKFLOW_TEST_URL` laufen die Servertests mit isoliertem SQLite als Testersatz. Dieses Ergebnis belegt keine PostgreSQL-Kompatibilität. Bei Berechtigungsproblemen im allgemeinen Windows-Temp-Verzeichnis für Pytest einen neuen, leeren Unterordner im ignorierten Verzeichnis `local` als `--basetemp` angeben. Pytest kann den Inhalt eines bestehenden Basisverzeichnisses entfernen.

| Datei | Umfang |
| --- | --- |
| `tests/test_database.py` | Lokale Migrationen, Rücknahme fehlgeschlagener Änderungen, Neustart, Validierung und Trennung externer IDs |
| `tests/test_deskflow.py` | Programmstart, Wechsel beider Betriebsarten, Aufgaben, Kalender, Suche, Demo, Ressourcenfreigabe, Farbschemata, Navigation und Animationen |
| `tests/test_remote.py` | Simulierter Anmeldespeicher und HTTP-Transport, Anmeldung, Abmeldung, Rollenansichten, Einstellungen, Adressen, Trennung der Server und Verbindungsfehler |
| `tests/test_server.py` | Authentifizierung, Fehlversuche, individuelle Salts, Sitzungsablauf, Sperrung, Passwortwechsel, Rollen, Objektregeln, Konfiguration und Transaktionen |

## PostgreSQL und HTTP

Der separate Windows-Prüflauf benötigt eine vollständige PostgreSQL-18-Binärdistribution mit `initdb.exe`, `pg_ctl.exe` und `postgres.exe` unter `local/pg18/bin` sowie den zugehörigen Bibliotheken und Datenverzeichnissen. Für die Entwicklung wurde das Windows-amd64-Testpaket von Zonky in Version 18.7.0 verwendet. Die Binärdateien sind nicht Bestandteil des Repositorys.

```powershell
.\.venv\Scripts\python.exe tools/check_postgres.py
```

Das Hilfsprogramm initialisiert einen kurzlebigen Cluster mit Zufallspasswort, SCRAM und Loopback-Bindung. Es erstellt für die Tests die Datenbank `deskflow_test`, führt Alembic zweimal bis zum aktuellen Stand aus und wiederholt die 16 Servertests dort. Der Testclient nutzt pro Fall eine zurückgerollte äußere Transaktion. Anschließend starten ein echtes Administratorkonto mit fiktiven Werten und ein lokaler Uvicorn-Prozess den HTTP-Prüflauf. Der Client prüft Status, Anmeldung, Konten, Rollen und Abmeldung mit einem flüchtigen Ersatz für den Anmeldespeicher. Zum Schluss werden die eigenen Prozesse beendet und der temporäre Cluster entfernt.

## Portfolio und manuelle Prüfungen

```powershell
.\.venv\Scripts\python.exe tools/screenshots.py
```

Das Werkzeug erzeugt die 13 Abbildungen unter `docs` neu. Es verwendet eine eigene INI-Datei, eine isolierte SQLite-Datenbank und fiktive Serverantworten. Vor der Aufnahme prüft es den geladenen Demozustand. Nach dem Schließen wartet es auf den Qt-Threadpool.

Vor einer Veröffentlichung die Bilder auf abgeschnittene Texte, private Angaben und Farbabweichungen prüfen. Den [Rollentest](USER_MANUAL.md) mit fiktiven Konten durchführen. Zusätzlich die vollständige Verbindung vom Windows-Client zum TLS-Server, die Compose-Umgebung und die Wiederherstellung aus Sicherungen überprüfen.

Zusätzlich wird der Übergang von Revision 0001 auf 0002 mit einem vorhandenen Testkonto geprüft. Die neuen Tests decken Passworttrennung, fehlende und abgelaufene Freigaben, Sitzungsbindung, Drosselung, Widerruf, Wiederherstellung, Navigationsmodi, Programmsymbole und das separate Backend-Fenster ab.

## Ergebnisse des Entwicklungsstands

| Prüfung | Ergebnis |
| --- | --- |
| Vor Änderungen | 48 Tests bestanden |
| Vollständige lokale Suite | 59 Tests bestanden, einschließlich der beiden Starttests und der Regressionen für DF-001 und DF-002 |
| PostgreSQL 18 unter Windows | 16 Servertests erneut bestanden. Beide Alembic-Läufe erfolgreich. Uvicorn, Status, Anmeldung, Konten, Rollen und Abmeldung über HTTP geprüft. |
| HTTPS-Client (früherer Prüflauf) | Ein isolierter lokaler HTTPS-Test mit kurzlebigem Zertifikat wurde ohne explizites Vertrauen abgewiesen. Mit dem Testzertifikat in der Prozesskonfiguration gelang die Statusabfrage. |
| Portfolio | 13 Aufnahmen mit fiktiven Daten erstellt und visuell geprüft |
| Gleichzeitige Administratoränderungen | Zwei Administratoren versuchten über HTTP gleichzeitig, das eigene Konto zu deaktivieren. PostgreSQL übernahm eine Änderung. Die andere Anfrage erhielt 409. Genau ein aktives Konto blieb erhalten. |
| Windows-Anmeldeinformationsspeicher (früherer Prüflauf) | Der Client speicherte mit simuliertem HTTP-Transport einen zufälligen Testwert unter einem eigenen Namen im echten Windows-Speicher. Lesen und Entfernen bei Abmeldung wurden verifiziert. |
| Code und Dokumentation | Ruff-Prüfung, Formatprüfung, Paketabhängigkeiten und Git-Differenzprüfung bestanden. Interne Verweise und externe Dokumentationslinks wurden geprüft. |

Die 16 Servertests sind in den 59 Tests enthalten. Die Wiederholung mit PostgreSQL ist ein zusätzlicher Prüflauf. Docker war nicht verfügbar. Ein Test der Compose-Laufzeit und eine Bereitstellung unter Linux stehen aus.

## Offene Prüfungen vor der Veröffentlichung von 0.3.0

Der [Entwicklungsfahrplan](project_plan.md) beschreibt den noch ausstehenden Aufbau der virtuellen Testumgebung. Die bisherigen Einzelprüfungen ersetzen keinen durchgängigen Test des Windows-Clients mit dem Ubuntu-Server.

| Prüfbereich | Erwartetes Ergebnis |
| --- | --- |
| Bereitstellung | Nach einem Neustart sind FastAPI und PostgreSQL mit dem vorgesehenen Schema verfügbar. Der Zugriff bleibt auf die vorgesehenen Dienste und Konten beschränkt. |
| TLS und Sitzungen | Der Client akzeptiert die gültige Zertifikatskette und lehnt falsche Hostnamen sowie unbekannte Aussteller ab. Bei Verbindungsverlust bleiben die Betriebsarten getrennt. |
| Sicherung und Wiederherstellung | In einer getrennten Umgebung stimmen Testkonten, Rollen und Konfiguration mit dem Sicherungsstand überein. Bereits widerrufene Sitzungen dürfen nach der Wiederherstellung keinen Zugriff ermöglichen. |
| Abschlussprüfung | Einzelplatzbetrieb, Anmeldung, Rechteentzug und Schutz des letzten Administrators bestehen die erneuten Prüfungen. Ergebnisse und offene Abweichungen sind dokumentiert. |

## Grenzen

Die Starlette-Testbibliothek meldet eine Abkündigung für den HTTPX-Testtransport. Die fachlichen Tests für fremde Teams und Projekte prüfen ausschließlich die Berechtigungsregel für zukünftige Module. Ein Test mit echten Fachobjekten ist erst nach deren Implementierung möglich.
