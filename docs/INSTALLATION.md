# Installation und Start

Voraussetzung ist Python 3.13 unter Windows. Führe die folgenden Befehle in PowerShell im Hauptverzeichnis des Repositorys aus. Wenn dort bereits eine virtuelle Umgebung mit Python 3.13 vorhanden ist, entfällt der erste Befehl.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m deskflow
```

PySide6 (ab 6.8 bis unter 7) wird über das Projekt installiert. SQLite gehört zur Python-Standardbibliothek. Ein Server, Docker und Google-Zugangsdaten sind für den Einzelplatzbetrieb mit 0.3.0 nicht erforderlich.

## Paket und Startverzeichnis prüfen

Eine editierbare Installation verweist auf den Quellbaum, aus dem sie eingerichtet wurde. Ein Wechsel des Arbeitsverzeichnisses wechselt diese Zuordnung nicht. Prüfe im gewünschten Projektverzeichnis zunächst den Interpreter und die Modulauflösung ohne geerbten Python-Suchpfad. Für eine getrennte Umgebung den Interpreterpfad entsprechend anpassen.

```powershell
$python = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $python -I -B -c "import sys, importlib.metadata as m, importlib.util as u; print(sys.version); print(m.version('deskflow')); print(u.find_spec('deskflow').origin)"
```

Bei der oben beschriebenen editierbaren Installation muss der Pfad zu `src\deskflow\__init__.py` im vorgesehenen Projekt gehören. Bei einer Abweichung zuerst die Umgebung klären. Für den Start aus einem anderen vertrauenswürdigen Ordner kann anschließend derselbe absolute Interpreterpfad mit `& $python -I -m deskflow` verwendet werden. Dieser reguläre Start nutzt das Windows-Profil.

### Entwicklungsprüfung P0.4a

Am 27.12.2026 wurden unter Windows Python 3.13.17 (64 Bit), PySide6 6.12.1, HTTPX 0.29.0, keyring 25.7.0, pytest 9.2.0 und Ruff 0.17.7 festgestellt. Diese Versionen liegen in den Bereichen aus [pyproject.toml](../pyproject.toml). Die Angaben sind eine Momentaufnahme. Die Projektdatei lässt mehrere Versionen zu.

Die vorhandene Umgebung meldete DeskFlow 0.3.0 in den Metadaten von `site-packages` und `src`. Aus einem temporären Verzeichnis verwies die isolierte Modulsuche auf den ursprünglichen Checkout. Die Versionsnummer allein unterscheidet die Entwicklungszweige daher nicht.

Die [Starttests](../tests/test_deskflow.py) setzen im Kindprozess den absoluten Quellpfad des geprüften Worktrees und starten den Moduleinstieg über `run_module` in einem fremden Verzeichnis. Sie vergleichen Modulpfad und angezeigte Anwendungsversion mit dem Projekt, laden das Symbol und prüfen nach einem Neustart synthetische Aufgaben und Termine. Qt läuft offscreen. Temporäre INI-Verzeichnisse ersetzen die Einstellungen, eine Attrappe liefert den lokalen Qt-Datenordner. DeskFlow bildet den SQLite-Pfad selbst. Im Arbeitsverzeichnis darf keine Datenbank entstehen.

Offen bleiben der native Windows-Profilpfad, die installierte GUI-Verknüpfung, eine frische Installation samt Paketinhalt, Update und Rückkehr zur vorherigen Version mit erhaltenen Testdaten sowie PostgreSQL-Migrationen und TLS-Prüfung im getrennten Labor.

## Erster Start im Einzelplatzbetrieb

Beim ersten Start legt DeskFlow die Datei **`deskflow.sqlite3`** im lokalen Qt-Anwendungsverzeichnis an. Unter Windows ist das üblicherweise `%LOCALAPPDATA%\DeskFlow`. Aufgaben, Termine und die Einstellung für den Demonstrationsmodus bleiben nach einem Neustart erhalten. Fenstergeometrie, Seitenleistenmodus und Darstellung speichert Qt weiterhin über `QSettings`.

Die Terminliste verwendet die lokale Uhrzeit. DeskFlow aktualisiert das Datenbankschema beim Start in einer Transaktion. Falls die Datenbank nicht geöffnet oder migriert werden kann, zeigt DeskFlow im Fenster eine Meldung und bietet einen erneuten Versuch an.

Vor einem Versionswechsel DeskFlow schließen und das lokale Datenverzeichnis geschützt sichern. Bei Startproblemen Schreibrechte und freien Speicher prüfen. Bei einem neueren Datenbankschema die passende Anwendungsversion verwenden. Die Datenbank nicht löschen.

Weitere Hinweise stehen im [Benutzerhandbuch](USER_MANUAL.md) und in der [Testdokumentation](TESTING.md).

## Virtueller Ubuntu-Server

Für die vorhandene VM die [Bereitstellungsanleitung](DEPLOYMENT.md) verwenden. Sie umfasst den HTTPS-Zugang, die Ersteinrichtung und das Wiederherstellungsverfahren. Eine zusätzliche Windows-Datenbank ist dafür nicht erforderlich.

## Lokale Serverentwicklung unter Windows

Alle folgenden Befehle im Projektverzeichnis ausführen. Für die Serverinstallation und Tests die vorhandene virtuelle Umgebung ergänzen.

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[server,dev]"
```

### PostgreSQL mit Docker Compose

Voraussetzung ist eine bereits installierte Docker-Umgebung mit Compose. Die Compose-Datei startet ausschließlich PostgreSQL 18, bindet den Port 5432 an die lokale IPv4-Loopback-Adresse und verwendet das benannte Volume `pgdata`. Bei einem ersten Start ein eigenes Datenbankpasswort wählen und in einem sicheren Speicher aufbewahren. Bei späteren Starts dasselbe Passwort verwenden. Das Passwort für die Datenbank ist unabhängig vom ersten DeskFlow-Konto.

```powershell
$env:POSTGRES_PASSWORD = [System.Net.NetworkCredential]::new('', (Read-Host 'PostgreSQL-Passwort' -AsSecureString)).Password
docker compose up -d --wait db
```

Die Vorgaben für Benutzer und Datenbank lauten jeweils `deskflow`. Die Umgebungsvariable gilt für diese PowerShell-Sitzung und ihre Kindprozesse. Keine Geheimnisse in Shell-Befehle, Protokolle oder das Repository schreiben. Zum Anhalten der Datenbank ohne Entfernen des Volumes dient `docker compose stop db`.

### Bereits vorhandenes PostgreSQL

Alternativ eine eigene leere Datenbank mit einem dafür vorgesehenen Konto bereitstellen. Für den lokalen Standardzugang dieselbe Passwortabfrage wie oben verwenden und den Docker-Befehl auslassen. Für abweichende Parameter hat `DESKFLOW_DATABASE_URL` Vorrang. Das Schema lautet `postgresql+psycopg://BENUTZER:PASSWORT@HOST:PORT/DATENBANK`. Sonderzeichen in den Zugangsdaten URL-kodieren. Externe Verbindungen benötigen `sslmode=verify-full` und eine passende vertrauenswürdige Zertifizierungsstelle. Die URL nur über einen geschützten Prozesskontext übergeben.

### Migration und erstes Administratorkonto

Vor jeder Aktualisierung eine geprüfte Sicherung erstellen. Die Migration vor dem Serverstart ausführen. Das Einrichtungsprogramm nur bei einer leeren Kontentabelle starten.

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m deskflow.server.bootstrap
```

In einer interaktiven Konsole den Benutzernamen und zweimal ein individuelles Passwort mit mindestens 15 Zeichen eingeben. Zulässig sind 3 bis 64 Zeichen aus lateinischen Buchstaben ohne Umlaute, Ziffern, Punkt, Bindestrich und Unterstrich. Namen werden kleingeschrieben. Das Programm lehnt weitere Ersteinrichtungen ab. Es gibt keine öffentliche Registrierungsroute.

### Server und Desktop starten

```powershell
.\.venv\Scripts\python.exe -m uvicorn deskflow.server.api:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
```

In einer zweiten PowerShell ohne Datenbankzugangsdaten den Status prüfen und den Client starten.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/status
.\.venv\Scripts\python.exe -m deskflow
```

In den Einstellungen den Mehrbenutzerbetrieb aktivieren. Die voreingestellte Adresse ist `http://127.0.0.1:8000`. Bei einem Serverneustart die Datenbankvariablen erneut bereitstellen. Uvicorn mit Strg+C beenden.

### Bestehenden Server aktualisieren

Server anhalten, Sicherung prüfen und mit den oben gesetzten Datenbankvariablen `.\.venv\Scripts\python.exe -m alembic upgrade head` ausführen. Revision `0002` ergänzt `backend_credentials` und `backend_approvals`. Konten, Rollen und lokale SQLite-Daten bleiben erhalten. Server und Desktop gemeinsam aktualisieren. Bestehende Administratoren richten beim ersten Öffnen von **Backend** ihr eigenes zusätzliches Passwort ein.

Bei vergessenem Administratorpasswort an einer geschützten Serverkonsole mit Datenbankzugriff `.\.venv\Scripts\python.exe -m deskflow.server.recover` ausführen. Das aktive Administratorkonto, sein reguläres Passwort und zweimal das neue Administratorpasswort eingeben. Ein ausstehender Erstpasswortwechsel muss vorher abgeschlossen sein. Alle Sitzungen dieses Kontos enden.

## Manueller Betrieb ohne Container

Die Servermodule benötigen keine laufende Qt-Oberfläche. Unter Linux mit Python 3.13 nach Bereitstellung der geschützten Datenbankkonfiguration im Projektverzeichnis ausführen.

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -e ".[server]"
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m deskflow.server.bootstrap
.venv/bin/python -m uvicorn deskflow.server.api:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
```

Für externen Zugriff zuerst einen geprüften TLS-Endpunkt mit passendem Hostnamen und vollständiger Zertifikatskette vorsehen. Der interne Prozess bleibt an localhost gebunden. Bei interner Zertifizierungsstelle verweist `DESKFLOW_CA_FILE` im Client auf das vertrauenswürdige PEM-Bündel. Keine Zertifikatsprüfung deaktivieren. Der manuelle Betrieb ohne Container unter Linux und der produktive TLS-Betrieb sind nicht verifiziert.

## Abhängigkeiten

| Paket | Zweck |
| --- | --- |
| PySide6 | Oberfläche, Signale und Threadpool |
| httpx | Zeitlich begrenzte HTTP-Anfragen im Client |
| keyring | Zugriff auf den Windows-Anmeldeinformationsspeicher |
| FastAPI und Uvicorn | REST-Endpunkte und ASGI-Server |
| Pydantic und email-validator | Typisierte Eingaben, Feldgrenzen und optionale E-Mail-Adressen |
| SQLAlchemy und psycopg mit Binärpaket | Parametrisierte Datenbankoperationen und PostgreSQL-Treiber ohne lokalen Compiler |
| Alembic | Versionierte Servermigrationen |
| argon2-cffi | Passwortbildung und Prüfung mit Argon2id |
| Pytest und Ruff | Testausführung, Codeprüfung und Formatierung |

Die Versionsgrenzen stehen in [pyproject.toml](../pyproject.toml).
