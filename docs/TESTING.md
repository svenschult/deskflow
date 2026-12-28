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

## P0.4 – Paketabnahme des Kandidaten 251311a

Die Prüfbasis `1b767ad` ergänzt gegenüber `251311a011052783dd3a33889a479550d44a3de2` nur die Release-Vorbereitung. Für den erneuten Linux-Lauf wurde der vollständige Git-Baum von `251311a` mit `git archive` in ein leeres temporäres Verzeichnis exportiert. Dort entstand mit `uv build --wheel --python 3.13` das Wheel `deskflow-0.3.0-py3-none-any.whl`. SHA-256 dieses einzelnen Builds ist `15a48988addac43f5b8fc9ea8d5d781c39273c6753564bb79d80ad8fd2b39598`.

1. In einer getrennten Umgebung mit Python 3.13.5 das Wheel und die deklarierten Abhängigkeiten einschließlich `server` und `dev` installieren. `uv pip check` bestätigte 50 kompatible Pakete. Das Archiv hatte weder doppelte Einträge noch ZIP-Prüffehler. Die Namenslisten und Bytes aller 34 Python-Module, fünf PNG-Dateien und einer ICO-Datei stimmten in Git, Wheel und Installation überein. Name, Version und GUI-Einstieg `deskflow = deskflow.app:main` entsprachen der Projektdatei.
2. Außerhalb des Quellbaums mit isoliertem Python-Suchpfad, temporärem Benutzerprofil, INI-Einstellungen und Qt offscreen starten. Die temporäre Prüfroutine kontrollierte den Import aus der Wheel-Umgebung, das Symbol und die angezeigte Version. Sie startete über `runpy` zuerst das Modul und in einem zweiten Prozess den erzeugten Linux-Starter. Über die Dialoge entstanden eine gestern fällige Testaufgabe und ein Termin von gestern 23 Uhr bis heute 1 Uhr. Beide blieben nach dem Neustart erhalten. In beiden Läufen ergaben die vier Filter in Menüfolge bei Aufgaben 1, 1, 0, 1 und bei Terminen 1, 1, 0, 0 Treffer.
3. Die installierte Serverfabrik mit SQLite im Arbeitsspeicher und FastAPI-TestClient lieferte für `GET /api/v1/status` HTTP 200 und `{"status":"ok"}`. Es lief kein DeskFlow-Serverdienst.
4. Vom Projektstamm mit dem Interpreter der Wheel-Umgebung ohne gesetzten Quellpfad, `DESKFLOW_TEST_URL` oder `DESKFLOW_CA_FILE` die Suite ausführen. Alle 246 Tests bestanden mit einer Starlette-Warnung zur HTTPX-Integration. Ruff und Formatprüfung bestanden. Die Starttests setzen in Kindprozessen ausdrücklich den Quellpfad. Der Inventarprüfer stammt aus dem Projekt. Schritt 2 belegt den installierten Desktop separat.

### TLS auf Loopback

Ein zusätzlicher manueller Versuch nutzte den installierten `Client` mit `DESKFLOW_CA_FILE` und einer kurzlebigen TLS-Attrappe auf `127.0.0.1` mit dynamischem Port. OpenSSL 3.5.10 erzeugte temporäre Testzertifikate nach dem Erweiterungsmuster aus [install.sh](../deployment/install.sh). Das Skript selbst wurde nicht ausgeführt.

Mit passendem IP-Eintrag und vertrauter Test-CA erreichte genau eine Statusanfrage die Attrappe. Das galt auch bei einem neu ausgestellten Zertifikat derselben CA mit neuem Schlüssel. Bei fremder Vertrauenswurzel, abweichendem IP-Eintrag oder abgelaufenem Zertifikat scheiterte jeweils der Handshake ohne HTTP-Anfrage. Der Client zeigte über seine Fehlerschnittstelle nur „Serverantwort oder Verbindung prüfen.“ Die fünf Fälle gehören nicht zur Pytest-Zahl. DNS-Namen, Windows-Vertrauen, automatischer Wechsel, Proxy und PostgreSQL bleiben im getrennten Labor zu prüfen.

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

## PostgreSQL 18 im isolierten Linux-Labor am 28.12.2026

Teilnachweis für `36df7deb08bae249e3d81f68fa78236ccf84b2e4` unter Debian 13.7 mit Python 3.13.5, Psycopg 3.3.11, SQLAlchemy 2.1.10, Alembic 1.20.1 und pytest 9.2.0. PostgreSQL 18.7 (18.7-1.pgdg13+5) und der Client stammen aus dem [PGDG-Archiv](https://apt.postgresql.org/pub/repos/apt/). Die Signatur der Paketliste wurde über InRelease mit dem Schlüsselfingerabdruck `B97B0AFCAA1A47F044F244A07FCC7D46ACCC4CF8` geprüft. Der SHA-256-Wert des Serverpakets war `c3c67b3eff04872768ba8f001dfd1c71486ec0f0c77d67afc0fe7943930ce3c7`. Auch libpq5 19.0 und die Debian-Bibliothek liburing2 2.9 wurden gegen signierte Paketverzeichnisse geprüft und nur temporär entpackt.

### Ablauf und beobachtete Ergebnisse

1. Je Prüflauf einen neuen unprivilegierten Cluster mit eigenen Zufallskennwörtern, SCRAM-SHA-256 und freiem Port anlegen. Unix-Sockets waren in der Cloud gesperrt. Sowohl die Serveradresse der SQL-Verbindung als auch `listen_addresses` ergaben ausschließlich `127.0.0.1`.
2. Drei leere Datenbanken mit der Alembic-Konfiguration des Projekts auf `0001` bringen. Alle fünf Rollen samt Berechtigungen mit `ROLES` vergleichen. In zwei Datenbanken je ein fiktives Administratorkonto per `bootstrap` und einen Konfigurationseintrag anlegen. Nach `0002` blieben Kontoname, Rollenzuordnung, Titel und Sitzungsdauer erhalten. Beide Backend-Tabellen waren vorhanden.
3. Vor `0002` in der zweiten Datenbank eine gleichnamige Testtabelle `backend_approvals` anlegen. Der erwartete Konflikt (SQLSTATE 42P07) ließ die Revision auf `0001`. Die zuvor im selben Schritt angelegte Tabelle `backend_credentials` war nach dem Abbruch nicht vorhanden. Nur die Testtabelle entfernen und erneut migrieren. Der zweite Versuch gelang. Die ausdrücklich gesperrte Rückmigration auf `0001` wurde abgewiesen und `0002` blieb erhalten. Das belegt den Transaktionsabbruch, keinen Rückweg aus einer Sicherung.
4. In der dritten Datenbank `deskflow_test` mit `DESKFLOW_TEST_URL` ausschließlich auf den neuen Loopback-Port zeigen. `python -m pytest -q tests/test_server.py` bestand zunächst mit der Einrichtungsrolle (21/21 in 12,71 s), dann auf einem frischen Cluster mit eigener Anwendungsrolle (21/21 in 12,14 s). Jeweils eine bekannte Starlette-Warnung zu httpx im TestClient. Die Rolle erhielt Verbindungsrecht zur Testdatenbank, Lese- und Schreibrechte auf Tabellen sowie Sequenznutzung. Das Anlegen im Schema public war ihr untersagt. Der Verbindungsversuch zur ersten Datenbank scheiterte wie vorgesehen nach Entzug von CONNECT für PUBLIC.
5. Die Servertests umfassen unter anderem Rollenentzug, Sperre und Widerruf der Backend-Freigabe. Nach den Testtransaktionen waren Konten, Mitgliedschaften, Sitzungen, Backend-Prüfwerte und Freigaben leer. Zusätzlich mit `create_app` und echtem SQLAlchemy-Verbindungspool über den FastAPI-TestClient anmelden. Nach einer separat festgeschriebenen Kontosperre wechselte `GET /api/v1/me` mit derselben Sitzung von 200 auf 401.
6. Beide gestarteten Instanzen mit `pg_ctl -m fast -w stop` beenden. Der Stopp wurde jeweils bestätigt und das Entfernen des eigenen temporären Clusterverzeichnisses geprüft. Auch der erste abgebrochene Start hinterließ kein Testverzeichnis.

Der TestClient arbeitete prozessintern. Es gab keinen externen API-Verkehr. Offen bleiben der Windows-Betrieb, TLS am Zielsystem, die vollständige Trennung der Betriebsrollen, parallele Änderungen unter Last, Sicherung und Wiederherstellung sowie Update und Rückkehr zur Vorversion. Die vollständige Anwendungssuite wurde bei diesem Datenbanklauf nicht wiederholt.

## PostgreSQL-Rücksicherung im isolierten Labor

Am 28.12.2026 auf Basis `8f2389a67b455f89517c1f30d73e6013e48ebe95` mit fiktiven Daten geprüft. Die Pakete entsprachen den zuvor über signierte PGDG- und Debian-Verzeichnisse geprüften SHA-256-Werten. Server, pg_dump und pg_restore meldeten 18.7. Für age und age-keygen 1.4.0 wurden das Go-Archiv 1.27.5, die Go-Prüfsummendatenbank und die [Modulprüfsumme](SICHERUNGSKONZEPT.md#p02--isolierter-empfängertest-mit-age-140) verwendet. Keine Systeminstallation.

### Checkliste und Befunde des erweiterten Laufs

- [x] Zwei temporäre Cluster nur an 127.0.0.1 mit getrennten Ports und zufälligen SCRAM-Zugängen starten. Datenbanken aus template0 anlegen. Die jeweilige Eigentümerrolle für Dump und Import hatte weder Superuser- noch Datenbank- oder Rollenerstellungsrechte.
- [x] Ausschließlich die Quelle mit Alembic auf 0002 bringen. Ersteinrichtung, Anmeldung, Backend-Freigabe, zweites Konto und Fehlanmeldung über DeskFlow mit FastAPI-TestClient und echtem Datenbankzugriff prüfen. Einen Konfigurationsmarker direkt im Testschema setzen. Vor der Aufnahme alle Schreiber anhalten.
- [x] Fest vorgegebene Mengen und Rollen prüfen. `pg_dump -Fc --exclude-table-data=public.sessions --exclude-table-data=public.backend_approvals` ausführen. Die Quelle hatte je eine aktive Sitzung und Freigabe. Den vollständigen Dump über Prozessleitungen im Speicher aufnehmen. Manifest und Dump getrennt mit age für einen temporären hybriden Empfänger verschlüsseln. Kein Klartext-Zwischendump auf dem Datenträger.
- [x] Vor dem Verpacken den SHA-256-Sollwert der Manifestbytes separat im Prüfprozess halten. Im erweiterten Lauf war er `afbbac4681ad35f5b0c7af35a4a28162f10d58c43a1b2c5a504163eed1a5a2ca`. Der Dump umfasste 16.398 Bytes, verschlüsselt 18.057 Bytes. Nach erfolgreichem Prozessende Manifest und Inhalt über `validate_contents` für das Profil server abgleichen und die vollständigen Dumpbytes mit dem Original vergleichen.
- [x] Anderen Testschlüssel, geändertes letztes Byte, abgeschnittenen verschlüsselten Dump, abweichenden Sollwert und abgeschnittenes verschlüsseltes Manifest einzeln ablehnen. Nach jedem Versuch blieb das Ziel ohne öffentliche Tabellen. Kein Aufruf von pg_restore für diese Fälle.
- [x] Nur den geprüften eigenen Dump über die Standardeingabe von `pg_restore --no-owner --no-acl --single-transaction --exit-on-error -d ZIEL` einlesen. In einer zusätzlichen Konfliktdatenbank des zweiten Clusters scheiterte der Import an der vorbereiteten Tabelle system_settings. Danach war ausschließlich diese Testtabelle vorhanden. Das eigentliche Ziel war vor dem Import leer.
- [x] Vor und nach dem Neustart des Zielclusters alle übernommenen Tabelleninhalte mit der ruhenden Quelle vergleichen. Identisch waren zwei Konten, fünf Rollen samt Rechten, zwei Mitgliedschaften, eine Konfiguration, acht Audit-Ereignisse, zwei Drosselungseinträge samt Fristen, ein Backend-Prüfwert und Revision 0002. Fünf validierte Fremdschlüsseldefinitionen und drei Sequenzstände stimmten überein. sessions und backend_approvals waren jeweils leer.
- [x] Nach Neustart alte Sitzung an /api/v1/me und /api/v1/users prüfen. Beide lieferten HTTP 401. Nach neuer Anmeldung lieferte die alte Backend-Freigabe HTTP 403. Mit neuer Freigabe waren beide Konten und der korrekte Konfigurationsmarker lesbar. Die erneute Quellprüfung bestätigte den unveränderten Referenzbestand und die ursprünglichen Sitzungs- und Freigabemengen.
- [x] Beide Cluster kontrolliert stoppen und die Entfernung der Datenverzeichnisse und temporären Testidentitäten prüfen.

Der erste erfolgreiche Lauf verwendete noch keine Drosselungseinträge. Der erweiterte Lauf ergänzte diese und den Neustart. Die bekannte Starlette-Warnung zum TestClient trat auf. Die Gesamtsuite wurde nicht wiederholt.

**Offen.** Das manuelle Labor hält die kleinen Nutzdaten vollständig im Speicher. Es belegt weder einen produktiven Sicherungsauftrag noch die externe Authentisierung des Sollwerts. Die Nachführung späterer Sperren, Löschungen und Passwortwechsel, Betriebsrollen und ACLs, Schlüsselverwaltung, Datenträgerfehler, große Bestände, TLS, Windows und ein gemeinsamer Wiederanlauf von Arbeitsplatz und Server bleiben ungeprüft.

## Konkurrierender Rechteentzug und Schemarückweg

Teilnachweis vom 28.12.2026 auf Basis `a5f20a9ac5c58b0117fda2fcb6b19d6ba9dc1a7d`. Zwei neue, unprivilegierte Cluster mit getrennten Zufallszugängen und Ports lauschten ausschließlich auf 127.0.0.1. Die Paketprüfsummen für PostgreSQL 18.7 und seine Werkzeuge entsprachen dem zuvor signaturgeprüften Laborstand. Für age 1.4.0 wurden das geprüfte Go-Archiv 1.27.5, die Go-Prüfsummendatenbank und die Modulprüfsumme verwendet.

### Zwei gleichzeitige Verwaltungsanfragen

- [x] Nach dem Update auf 0002 zwei fiktive Administratoren über getrennte FastAPI-TestClients, SQLAlchemy-Pools, Sitzungen und Backend-Freigaben anmelden. Beide konnten zunächst die Kontenliste lesen.
- [x] Die erste Anfrage änderte über `PUT /api/v1/users/2` die Mitgliedschaft des zweiten Kontos auf Mitarbeiter. Ein Ereignis am ersten Pool hielt die Transaktion unmittelbar vor dem Commit an. Das zweite Konto versuchte parallel, über `PUT /api/v1/roles/Mitarbeiter` die Rollenrechte zu leeren. PostgreSQL zeigte in `pg_locks` eine wartende Advisory Lock-Anforderung mit blockierendem Prozess. Die zweite Anfrage war noch nicht abgeschlossen.
- [x] Den Commit zulassen. Die erste Anfrage meldete HTTP 200, die wartende Änderung HTTP 401. Die Mitarbeiterrechte blieben unverändert. Erst nach bestätigtem Entzug folgten fünf weitere Paare aus Kontenabfrage und Rollenänderung mit der alten Sitzung. Alle zehn Anfragen und die eigene Profilabfrage ergaben 401. Das erste Konto behielt Zugriff.
- [x] Nach erneuter Anmeldung erhielt das zweite Konto beim Lesen der Kontenliste und Ändern der Rolle jeweils 403. Die anschließende berechtigte Änderung der Mitarbeiterrolle durch den ersten Administrator ergab 200 und machte die zweite Sitzung ungültig (401). Nach Neuanmeldung fehlte `Aufgaben.eigene` in der Berechtigungsliste.

Geprüft wurde diese Reihenfolge an vorhandenen Verwaltungsrouten. Das Ergebnis sagt nichts über bereits autorisierte Lesevorgänge, beliebige zeitliche Abläufe, Last oder fachliche Teamzugriffe aus. Der TestClient arbeitete prozessintern. Die bekannte Starlette-Warnung zu httpx blieb bestehen.

### Rückkehr zum Datenstand vor dem Update

- [x] Vor dem Update auf der ruhenden Quelle in Revision 0001 zwei Konten, zwei Administratorzuordnungen, fünf Rollen, eine Konfiguration und zwei Audit-Ereignisse prüfen. Sitzungen und Drosselungseinträge waren leer. Mit `pg_dump -Fc --exclude-table-data=public.sessions` ausschließlich über Prozessleitungen sichern. Dump und separates Labormanifest mit Revision, Länge und SHA-256 im Speicher über age verschlüsseln. Den Sollwert vor der Verschlüsselung getrennt im Prüfprozess halten.
- [x] Die Quelle auf 0002 aktualisieren und dort den beschriebenen Rechteentzug durchführen. Erst danach beide Bestandteile vollständig entschlüsseln. Der Manifest-Sollwert `31d9f8e9a1871b3b8cd4546811e94e803b5723ae9c8446e36ba242b96be95e31`, die Revision, 13.451 Dumpbytes und deren Prüfsumme stimmten. Der separate Laborvergleich erweitert das produktive Inventarformat nicht.
- [x] In der leeren Datenbank aus template0 des zweiten Clusters über `pg_restore --no-owner --no-acl --exit-on-error --single-transaction` wiederherstellen. Alle acht öffentlichen Tabellen samt Inhalten, 29 Spaltendefinitionen, drei validierte Fremdschlüsseldefinitionen und drei Sequenzstände entsprachen dem Ausgangsbestand. Die Quelle blieb auf 0002 mit der geänderten Mitgliedschaft.
- [x] Beide Cluster stoppen und die Entfernung der Datenverzeichnisse sowie der Testidentität prüfen. Keine Klartext-Dumpdatei und keine API am zurückgesicherten Ziel.

**Freigabe gesperrt.** Der alte Stand enthielt erwartungsgemäß wieder die frühere Administratorzuordnung. Vor einer Nutzung sind spätere Rechteentzüge, Sperren, Löschungen und Passwortänderungen aus einem unabhängigen Nachweis nachzuführen. Fehlt dieser, müssen die betroffenen Zugänge gesperrt bleiben. Der Sollwert im Prüfprozess belegt keine externe Herkunft. Der Tag v0.2.0 enthält keine Servermigration und v0.3.0 bereits beide Revisionen. Ein passendes Vorversionsprogramm wurde daher nicht gestartet. Geprüft ist nur der Schemarückweg. Windows, Zielbetrieb mit TLS und vollständiger Versionswechsel bleiben offen. Die Gesamtsuite wurde nicht wiederholt.

## PostgreSQL-Quarantäne am getrennten Testziel

Teilnachweis vom 28.12.2026 auf Basis `f88c75c92d3374916159a2150fe4a2ff470eaaf4`. Der temporäre Prüfablauf nutzte die unveränderte Funktion [`_block`](../src/deskflow/server/quarantine.py) auf PostgreSQL. Der öffentliche SQLite-Testzugang und der produktive Startpfad blieben unverändert.

- [x] Zwei neue unprivilegierte Cluster nur auf 127.0.0.1 mit eigenen Ports und zufälligen SCRAM-Zugängen starten. Die Paketprüfsummen entsprachen der signaturgeprüften Laborlieferung. Server, pg_dump und pg_restore meldeten 18.7. Die Hashes beider age-Werkzeuge stimmten mit dem geprüften Build von age 1.4.0 überein.
- [x] Quelle auf 0002 einrichten. Zwei fiktive Administratoren konnten mit jeweils eigener Sitzung und Backend-Freigabe die Kontenliste lesen (HTTP 200). Die Quelle enthielt zwei Rollenzuordnungen, fünf Rollen und zwei Backend-Prüfwerte.
- [x] Eigenen Custom-Dump ohne Sitzungs- und Freigabezeilen erstellen. Dump und Labormanifest getrennt mit age über Prozessleitungen verschlüsseln. Nach vollständiger Entschlüsselung den vorab separat im Speicher gehaltenen Manifest-Sollwert `67a279b8b1d06bdc65e3d80fb694f04451e63f09dd0798e34fd6cd616703f45e`, Revision, Länge (16.540 Bytes) und SHA-256 des Dumps abgleichen. Keine Klartext-Dumpdatei.
- [x] Im zweiten Cluster zwei leere Datenbanken aus template0 prüfen. Datenbankname, Port und eingeschränkte Rollenattribute vor dem Import kontrollieren. Jeweils in einer Transaktion ohne Eigentümer- und ACL-Übernahme rücksichern. Beide Tabellen für Sitzungen und Freigaben waren leer. Die übrigen Inhalte entsprachen der Quelle. Ausschließlich für den Widerrufstest anschließend beide fiktiven Sitzungen und Freigaben aus dem Arbeitsspeicher wieder einsetzen. Vor der Sperre lief keine Ziel-API.
- [x] Im Fehlerziel unmittelbar vor der zweiten Kontoänderung einen SQL-Fehler auslösen (22012). Zu diesem Zeitpunkt war genau ein Konto inaktiv. Nach dem Rollback entsprachen alle zehn Tabellen über eine neue Verbindung wieder dem Ausgangsbestand. Dieses Ziel enthielt also weiterhin alte Rechte. Es blieb isoliert, erhielt nie eine API und wurde verworfen.
- [x] Im Erfolgsziel die Sperre und Abschlussprüfung in einer eigenen Transaktion ausführen. Beide Konten waren inaktiv und die neuen Passwortprüfwerte lehnten beide alten Passwörter ab. Alle fünf Rollen hatten leere Rechtelisten. Mitgliedschaften, Sitzungen, Backend-Freigaben und Backend-Prüfwerte waren entfernt. Erst nach dem Commit die API per FastAPI-TestClient anbinden.
- [x] Vor und nach Neustart des Zielclusters je zwei Neuanmeldungen mit alten Passwörtern, acht Lesezugriffe mit den alten Sitzungen und Freigaben auf me, users, roles und settings sowie zwei Backend-Anmeldungen mit den bisherigen Passwörtern versuchen. Alle 24 Antworten waren HTTP 401. Die Ersteinrichtung über `bootstrap` wurde beide Male abgewiesen. Die Datenbankprüfungen bestätigten die Sperre auch nach den Anfragen.
- [x] Alle zehn Quelltabellen blieben inhaltlich unverändert. Beide Cluster wurden gestoppt, ihre Verzeichnisse und die temporäre age-Identität entfernt.

**Grenzen.** Das Labor erzwang die Isolation durch getrennte Testdatenbanken und die Reihenfolge der Aufrufe. Es gibt keine automatische Sperre beim produktiven Import. Ein Rollback allein schützt das zurückgesicherte Ziel nicht. Bei Fehler darf es weder angebunden noch freigegeben werden. Der Sollwert belegt keine Aktualität der Rechte. Vertrauensquelle, Nachführung späterer Löschungen, Sperren und Passwortwechsel, unabhängige Betreiberfreigabe und vollständiger Wiederanlauf bleiben offen. Die bekannte Starlette-Warnung zum TestClient trat auf. Für diesen Dokumentationsstand wurde die Gesamtsuite nicht wiederholt.

### Einmalige Windows-Teilprüfung des installierten Pakets

Der [Workflow](../.github/workflows/windows-abnahme.yml) ist für den ersten Push beim Anlegen von `test/windows-abnahme-korrektur` im öffentlichen Originalrepository vorgesehen. Wird der Branch zuerst auf dem Basiscommit `ffe076fc78239b579531bacd130563eb75fdb8a4` angelegt, ist alternativ der direkte Übergang von genau dieser Basis zum Prüfcommit zulässig. Nur der erste Laufversuch darf den Standardrunner `windows-2025` für höchstens 15 Minuten verwenden. Keine geplanten Läufe, weiteren Push-Tests, eigenen Runner, gespeicherten Anmeldedaten des Checkouts, Cache-Uploads oder Artefakte. Die offiziellen Actions sind auf die Commits von checkout v6.1.0 und setup-python v6.3.0 festgelegt.

1. Mit Python 3.13 in einer temporären Umgebung ein Wheel bauen, mit den Projektoptionen `server` und `dev` installieren und `pip check` ausführen. Die Abhängigkeiten werden innerhalb der Projektvorgaben neu aufgelöst.
2. Außerhalb des Quellbaums mit [windows_abnahme.py](../tools/windows_abnahme.py) Version, Importort, Desktop-Einstieg und die Bytes aller versionierten Paketdateien mit Wheel und Installation vergleichen.
3. Nur im kurzlebigen GitHub-Windows-Profil den DeskFlow-Client mit MockTransport anmelden und abmelden. Zufälliger Dienstname, einmalige Sitzungs-ID und flüchtiger Testwert begrenzen den Zugriff auf den Testeintrag. Der Abschluss prüft die Entfernung auch im Fehlerfall. Eine notwendige Nachbereinigung zählt als Fehler. Bei hartem Abbruch entfällt der Python-Abschluss und die Entsorgung des Runners bleibt die letzte Grenze.
4. Die synthetische Suite mit Qt offscreen ausführen. Nur dem pytest-Unterprozess die Projektwurzel über `PYTHONPATH` für Testhilfen übergeben. `src` bleibt außerhalb des Suchpfads. Keine externe Testdatenbank. Ohne verifizierte Windows-Binärdateien für age bleiben die zugehörigen Tests übersprungen. Weitere Auslassungen wie fehlende Symlink-Rechte einzeln prüfen.

Für den Nachweis Commit, Runner, Ergebnis der Paket- und Speicherprüfung sowie Testzahlen und Auslassungsgründe aus dem tatsächlichen Lauf festhalten. Ohne bestätigten Lauf bleibt die Windows-Prüfung offen. Keine Aussage über sichtbare Darstellung, Benutzer-PC, Installer, produktives Netzwerk oder Wiederherstellung.
