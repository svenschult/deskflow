# DeskFlow im lokalen Ubuntu-Labor

## Voraussetzungen und Grenzen

Die vorhandene VirtualBox-VM DeskFlow-Lab verwendet Ubuntu Server 24.04.5 LTS, zwei virtuelle CPUs, 4 GB RAM und bei der Prüfung 24 GiB freien Speicher. Docker 29.10.2 und Compose 5.8.1 laufen im Gast. Der Host benötigt Vagrant, die vorhandene Vagrant-Konfiguration unter `$HOME\DeskFlow-Lab` und die [Windows-Installation](INSTALLATION.md). Alle PowerShell-Befehle beginnen im Projektverzeichnis.

Das Labor ist keine öffentliche Produktionsumgebung. Die Bereitstellung setzt die bestehende NAT-Konfiguration voraus. SSH ist unter 127.0.0.1:2222 erreichbar. VirtualBox leitet 127.0.0.1:8443 an 10.0.2.15:443 weiter. Nur Nginx veröffentlicht einen Port am NAT-Adapter. Bei Änderungen an der VM zuerst die Bindungen überprüfen. Keine Netzwerkbrücke hinzufügen.

## Installation und Aktualisierung

Vor einer Aktualisierung eine Sicherung anlegen und ein Wartungsfenster vereinbaren. Nur geprüfte lokale Änderungen bereitstellen. Die Übertragung verwendet den Arbeitsbaum einschließlich noch nicht eingecheckter Inhalte.

```powershell
.\deployment\deploy.ps1
```

`package.py` verpackt die von Git erfassten Servermodule, Berechtigungsdefinitionen, Migrationen und ausgewählte Konfigurationsdateien. Auch die fest aufgeführten Bereitstellungsdateien müssen im Git-Index stehen. Das Skript liest die aktuellen UTF-8-Texte der Arbeitskopie einschließlich lokaler Änderungen und vereinheitlicht Zeilenenden. Vorher den Quellstand prüfen. Die Pfadauswahl erkennt keine vertraulichen Inhalte in erlaubten Dateien.

Das Skript schreibt zunächst eine temporäre Datei im Zielverzeichnis. Es entpackt das Ergebnis zur Prüfung im Arbeitsspeicher und vergleicht Dateiliste und Inhalte mit den eingelesenen Quellen. Erst dann ersetzt es `local/deskflow.tar.gz` atomar und gibt die SHA-256-Prüfsumme aus. Bei einem Fehler vor dem Austausch kann das bisherige Archiv noch vorhanden sein. In diesem Fall die Übertragung abbrechen. Ein erfolgreicher Hashvergleich bestätigt weder die Herkunft noch die fachliche Richtigkeit der Quellen.

Vagrant überträgt es in das Gastkonto. Die Installation prüft SHA-256 nach Übernahme ins geschützte Zielverzeichnis und entpackt nach `/opt/deskflow/app`. Alte Archive bleiben im Gast erhalten und sollten nach kontrollierter Prüfung entfernt werden. Bei Umbenennungen oder entfernten Modulen den vorhandenen Zielbaum vor dem nächsten Update prüfen.

`install.sh` prüft Host und Adresse, erzeugt beim ersten Lauf Schlüssel und Passwörter und baut ein Python-3.13-Abbild mit der Abhängigkeitsgruppe `server`. Bei laufender API sichert es PostgreSQL und stoppt die Anwendungsdienste vor der Migration. Bei einem Fehler den Zustand prüfen, keine Volumes löschen und das private Verzeichnis nicht neu erzeugen. Das Skript startet die Dienste nach erfolgreicher Migration. Die Daten bleiben im Volume `deskflow_pgdata`. Die Compose-Datei im Repository-Hauptverzeichnis dient ausschließlich der separaten Windows-Entwicklung.

### Versionskontrolle für 0.3.0

Nach der Übertragung im Gast als root unter `/opt/deskflow/app/deployment` den Quellstand, das Abbild und den laufenden API-Container prüfen. Alle drei Ausgaben müssen dieselbe Paketversion zeigen.

```bash
grep '^version =' ../pyproject.toml
docker run --rm --network none --read-only --entrypoint grep deskflow-api:lab '^version =' /srv/pyproject.toml
docker compose exec -T api grep '^version =' pyproject.toml
```

Bei einer Abweichung die Freigabe aussetzen. Erst die Quelldateien kontrollieren. Bei veraltetem Build-Kontext im Wartungsfenster den Zeitstempel betroffener Dateien mit `touch` aktualisieren und `docker compose build --no-cache api` ausführen. Nach erfolgreicher Abbildprüfung mit `docker compose up --no-deps --force-recreate -d --wait api` nur die API erneuern. Danach Version, Datenbestand und `bash status.sh` erneut prüfen.

## Erstes Konto und Client

Einmalig in einer persönlichen PowerShell mit interaktivem Terminal ausführen.

```powershell
$env:VAGRANT_CWD = Join-Path $HOME 'DeskFlow-Lab'
$vagrant = Join-Path $env:ProgramFiles 'Vagrant\bin\vagrant.exe'
& $vagrant ssh -c 'sudo docker exec -it deskflow-api-1 python run.py admin'
```

Benutzername und zweimal das persönliche Passwort mit mindestens 15 Zeichen eingeben. Keine Passwörter als Argumente übergeben. Die Einrichtung verweigert weitere Erstkonten. Bei der ersten Backend-Anmeldung das getrennte Administratorpasswort einrichten. Für eine autorisierte Wiederherstellung an der geschützten Konsole im obigen Aufruf `admin` durch `recover` ersetzen.

```powershell
$env:DESKFLOW_CA_FILE = (Resolve-Path .\local\deskflow-lab.crt).Path
.\.venv\Scripts\python.exe -m deskflow
```

In den Einstellungen den Mehrbenutzerbetrieb wählen, `https://127.0.0.1:8443` eintragen und die Verbindung testen. Alternativ funktioniert `https://localhost:8443`. Der Desktop benötigt die Variable bei jedem Start aus einer neuen Shell. Sie gilt für die Serververbindungen dieses Prozesses. Bei Zertifikatsfehlern Datum, Namen, CA und Laufzeit prüfen. Das öffentliche CA-Zertifikat kann über dieselbe Vagrant-Verbindung erneut bezogen werden.

```powershell
& $vagrant ssh -c 'sudo cat /opt/deskflow/private/ca.crt' | Set-Content -Encoding ascii .\local\deskflow-lab.crt
```

## Betrieb im Gast

Mit `& $vagrant ssh` verbinden. Anschließend im Gast ausführen.

```bash
sudo -i
cd /opt/deskflow/app/deployment
bash status.sh
docker compose stop proxy api db
docker compose up -d --wait db api proxy
bash status.sh
```

Status und Start sind auch unabhängig vom Stopp verwendbar. Die Neustartrichtlinie lautet `unless-stopped`. Nach einem Ubuntu-Neustart auch die HTTPS-Verbindung von Windows prüfen.

## Sicherung und Wiederherstellung

Im selben Verzeichnis als root ausführen.

```bash
bash backup.sh
```

Das Skript schreibt ein PostgreSQL-Archiv im Custom-Format nach `/opt/deskflow/backups` und prüft das Inhaltsverzeichnis. Nur abgeschlossene Archive erhalten die Endung `.dump`. Sicherungen enthalten personenbezogene Daten und Passwortprüfwerte. Verzeichnisrechte 0700 und Dateirechte 0600 beschränken den Zugriff. Es gibt keine automatische Löschung, externe Kopie oder Verschlüsselung des Archivs. Vor produktiver Nutzung Aufbewahrung, verschlüsselte externe Sicherung und Wiederherstellung des Rollen- und Schlüsselmaterials regeln.

Die Wiederherstellung nimmt ausschließlich den Dateinamen eines vertrauenswürdigen eigenen Archivs an. Den Platzhalter durch den von der Sicherung ausgegebenen Basisnamen ersetzen.

```bash
bash restore.sh DATEINAME.dump
```

Die Zieldatenbank erhält einen zufälligen Namen mit Präfix `restore_`. Die Wiederherstellung setzt die vorhandenen Clusterrollen voraus. Sie erfolgt in einer Transaktion ohne Überschreiben des Quellbestands. Sitzungs- und Backend-Freigabedaten sind vom Dump ausgenommen. Der Prüfbestand bleibt für den Vergleich erhalten. Es gibt keine automatische Umschaltung. Eine Wiederherstellung nach vollständigem Verlust des VM-Datenträgers ist damit allein nicht möglich.

## Getrennter Testbetrieb

Nur bei freiem HTTPS-Port vor der Ersteinrichtung oder in einem vereinbarten Wartungsfenster verwenden. Der Testaufbau beansprucht dieselbe Weiterleitung und verwendet eine eigene CA, ein separates Compose-Projekt und eine flüchtige PostgreSQL-Datenbank. Der Test setzt eine leere Testdatenbank voraus.

```powershell
.\deployment\deploy.ps1 -Testlauf
.\.venv\Scripts\python.exe deployment\check_lab.py
```

Die Skripte für Status und Sicherung unter `/opt/deskflow/test/app/deployment` verwenden den Testkontext. Vor der Rückkehr zur dauerhaften Instanz den Testbetrieb im Gast beenden. Dabei geht der flüchtige Testdatenbestand verloren.

```bash
cd /opt/deskflow/test/app/deployment
source ./context.sh
docker compose stop proxy api db
```

Danach die regulären Dienste aus dem dauerhaften Verzeichnis starten. Die [Testdokumentation](TESTING.md) unterscheidet den geprüften Ablauf von offenen Betriebsprüfungen.
