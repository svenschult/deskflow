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

Die ursprünglichen Prüfläufe umfassten zunächst 59 und später 63 Tests. Bei der Paketprüfung P0.4c bestanden alle 226 Tests. Ohne `DESKFLOW_TEST_URL` laufen die Servertests mit isoliertem SQLite als Testersatz. Dieses Ergebnis belegt keine PostgreSQL-Kompatibilität. Bei Berechtigungsproblemen im allgemeinen Windows-Temp-Verzeichnis für Pytest einen neuen, leeren Unterordner im ignorierten Verzeichnis `local` als `--basetemp` angeben. Pytest kann den Inhalt eines bestehenden Basisverzeichnisses entfernen.

| Datei | Umfang |
| --- | --- |
| `tests/test_database.py` | Lokale Migrationen, Rücknahme fehlgeschlagener Änderungen, Neustart, Validierung und Trennung externer IDs |
| `tests/test_deskflow.py` | Programmstart, Wechsel beider Betriebsarten, Aufgaben, Kalender, Suche, Demo, Ressourcenfreigabe, Farbschemata, Navigation und Animationen |
| `tests/test_remote.py` | Simulierter Anmeldespeicher und HTTP-Transport, Anmeldung, Abmeldung, Rollenansichten, Einstellungen, Adressen, Trennung der Server und Verbindungsfehler |
| `tests/test_server.py` | Authentifizierung, Fehlversuche, individuelle Salts, Sitzungsablauf, Sperrung, Passwortwechsel, Rollen, Objektregeln, Konfiguration und Transaktionen |

## Wheel lokal prüfen

P0.4c wurde in einer getrennten Linux-Umgebung mit Python 3.13.5 und setuptools 84.2.1 geprüft. Ausgangspunkt war Commit `5eedf788c993ee8f416f41ddc1135220019cb855`. Das Wheel `deskflow-0.3.0-py3-none-any.whl` blieb im temporären Verzeichnis. Seine SHA-256-Prüfsumme war `dea199e71ff38ecf55d56c09b3254fbf8172bbd57d1670c95995b3a8c2262150`. Sie kennzeichnet diesen einzelnen Build. Zeitstempel und Werkzeugstände können den Wert bei einem erneuten Build verändern.

### Ablauf und Prüfkriterien

1. Aus einem festgehaltenen Commit nur `pyproject.toml`, `README.md` und `src/deskflow` mit `git archive` in ein leeres temporäres Quellverzeichnis übertragen. Dort mit `uv build --offline --wheel --python 3.13` und bereits zwischengespeicherten Bauwerkzeugen das Paket erstellen. Ein leeres Ziel verhindert die Verwechslung mit älteren Wheels.
2. Mit `uv venv --python 3.13` eine eigene Umgebung anlegen. Das konkrete Wheel mit `uv pip install --offline --no-deps` in dieser Umgebung installieren. Die zuvor festgehaltenen Versionen der Desktop-, Server- und Testabhängigkeiten aus dem lokalen Cache ergänzen. Mit `uv pip check` prüfen. Im Versuch waren alle 50 installierten Pakete kompatibel.
3. Mit `zipfile` doppelte Archivnamen ausschließen. Die Dateiliste außerhalb von `.dist-info` muss genau den versionierten Dateien unter `src/deskflow` ohne das Präfix `src/` entsprechen. Für jede Datei die Bytes aus Git, Archiv und Installation vergleichen. Alle 34 Python-Dateien einschließlich `theme.py` und aller Servermodule sowie fünf PNG-Dateien und ein ICO stimmten überein. Paketname, Version und GUI-Einstieg entsprachen der Projektdatei.
4. Außerhalb des Repositorys ohne geerbten Python-Suchpfad starten. Prüfen, dass Desktop- und Servermodule aus der neuen Umgebung stammen. Im Test liefen der Moduleinstieg und der erzeugte Linux-Starter über `runpy` mit Qt offscreen, temporärem Benutzerprofil und getrennten INI-Einstellungen. Das Hauptfenster zeigte ein ladbares Symbol. Eine synthetische Aufgabe aus dem ersten Lauf war beim zweiten Start vorhanden.
5. Die für Uvicorn vorgesehene Factory `deskflow.server.api:create_app` mit einer SQLite-Testdatenbank im Arbeitsspeicher laden. Der FastAPI-Testclient erhielt bei `GET /api/v1/status` HTTP 200 und den Status `ok`. Die Serverabhängigkeiten gehören zur optionalen Gruppe `server`.
6. Die Tests mit dem Python-Interpreter der Wheel-Umgebung vom Projektstamm aus starten. `DESKFLOW_TEST_URL` und `DESKFLOW_CA_FILE` bleiben ungesetzt. Der Inventartest importiert das separate Hilfsmodul `tools.backup_inventory`. Die Starttests wählen ausdrücklich den Quellbaum. Alle 226 Tests bestanden mit einer Starlette-Warnung. Für den installierten Desktop gilt der gesonderte Nachweis aus Schritt 4.

Der [Containeraufbau](../deployment/Dockerfile) kopiert ausgewählte Serverquellen und Migrationen separat. Vor einer Aktualisierung den Inhalt des tatsächlich gebauten Images mit dem vorgesehenen Commit vergleichen und die [Betriebsprüfung](DEPLOYMENT.md) durchführen. Das Wheel allein belegt weder den Stand eines Containers noch den Betrieb unter Windows, mit PostgreSQL oder mit TLS.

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

## Ergebnisse für 0.3.0

| Prüfung | Ergebnis |
| --- | --- |
| Ursprünglicher Ausgangsstand | 59 Tests bestanden |
| Damalige vollständige lokale Suite | 63 Tests bestanden, einschließlich der beiden Starttests und der Regressionen für DF-001 und DF-002 |
| PostgreSQL 18 unter Windows | 16 Servertests erneut bestanden. Beide Alembic-Läufe erfolgreich. Uvicorn, Status, Anmeldung, Konten, Rollen und Abmeldung über HTTP geprüft. |
| HTTPS-Client (früherer Prüflauf) | Ein isolierter lokaler HTTPS-Test mit kurzlebigem Zertifikat wurde ohne explizites Vertrauen abgewiesen. Mit dem Testzertifikat in der Prozesskonfiguration gelang die Statusabfrage. |
| Portfolio | 13 Aufnahmen mit fiktiven Daten erstellt und visuell geprüft |
| Gleichzeitige Administratoränderungen | Zwei Administratoren versuchten über HTTP gleichzeitig, das eigene Konto zu deaktivieren. PostgreSQL übernahm eine Änderung. Die andere Anfrage erhielt 409. Genau ein aktives Konto blieb erhalten. |
| Windows-Anmeldeinformationsspeicher (früherer Prüflauf) | Der Client speicherte mit simuliertem HTTP-Transport einen zufälligen Testwert unter einem eigenen Namen im echten Windows-Speicher. Lesen und Entfernen bei Abmeldung wurden verifiziert. |
| Code und Dokumentation | Ruff-Prüfung, Formatprüfung, Paketabhängigkeiten und Git-Differenzprüfung bestanden. Interne Verweise und externe Dokumentationslinks wurden geprüft. |

Die 16 Servertests waren in den damaligen 63 Tests enthalten. Die Wiederholung mit PostgreSQL ist ein zusätzlicher Prüflauf.

## Regression DF-003

Sieben Fälle in `test_backend_window` liefen zusätzlich mit dem nativen Windows-Qt-Plugin und simulierten API-Antworten. Geprüft wurden Fensterschließung, Rückkehrschaltfläche, Escape, ungespeicherte Eingaben, Zeitablauf, Abmeldung und fehlende Serverbestätigung. Die Tests kontrollieren auch wiederholtes Öffnen, den Erhalt der Ansicht und die Aktivierung nach Minimierung. Der serverseitige Widerruf wurde gesondert mit PostgreSQL geprüft. Die zusätzliche Ausführung erhöht die Zahl der unterschiedlichen Tests nicht.

## Ubuntu-Labor unter VirtualBox

Der [Bereitstellungsablauf](DEPLOYMENT.md) wurde mit Docker und Compose ausgeführt. Die zweite Installation behielt die PostgreSQL-Clusterkennung bei. Die Datenbankverbindung der laufenden API verwendete TLS 1.3. Nach der persönlichen Ersteinrichtung wurde ein aktives Administratorkonto gezählt und ein Archiv mit Modus 0600 angelegt. Wiederhergestellt wurden ausschließlich fiktive Daten. Der Proxy war der einzige Dienst mit einer Portbindung. Die Container liefen ohne privilegierten Modus. Die Serverabhängigkeiten bestanden pip check.

| Prüfung | Ergebnis |
| --- | --- |
| Windows-Transport | Der originale DeskFlow-Client erreichte den Status über 127.0.0.1 und localhost. Eine unbekannte CA, eine fremde Labor-CA und ein abweichender Hostname wurden abgewiesen. |
| Isolierter Testbetrieb | Anmeldung, zusätzliches Administratorpasswort, Anlage eines zweiten Kontos, Abruf von fünf Rollen, Sperrung, Ablehnung ohne Freigabe, falsches Backend-Passwort, erneute Freigabe und Abmeldung erfolgreich. Der Test verwendete einen flüchtigen Anmeldespeicher. |
| Verbindungsverlust | Nach Stopp des Testproxys meldete der Client einen Verbindungsfehler und behielt die HTTPS-Adresse. |
| Wiederherstellung | Zwei Konten und fünf Rollen wiederhergestellt. Konten, Mitgliedschaften, Rollen, Systemeinstellungen, Ereignisse, Backend-Prüfwerte und Migrationsstand stimmten überein. Zwei vorbereitete Sitzungen wurden nicht übernommen. Die Anwendungsrolle konnte Konten lesen und die Alembic-Version nicht ändern. |

Nach einer lesbaren Sicherung wurde Ubuntu kontrolliert neu gestartet. PostgreSQL, API und Nginx starteten automatisch. Die Clusterkennung, die Prüfsumme des logischen Datenbestands und die Anzahl aktiver Systemadministratoren blieben erhalten. Die Paketversion wurde im Windows-Projekt und im laufenden API-Container geprüft. Offen bleiben der persönliche interaktive Desktop-Durchlauf und die Wiederherstellung bei Verlust der VM. Die Prüfung mit dem Windows-Client verwendete die Transportklasse ohne Bedienung der grafischen Oberfläche.

## Grenzen

Die Starlette-Testbibliothek meldet eine Abkündigung für den HTTPX-Testtransport. Die fachlichen Tests für fremde Teams und Projekte prüfen ausschließlich die Berechtigungsregel für zukünftige Module. Ein Test mit echten Fachobjekten ist erst nach deren Implementierung möglich.
