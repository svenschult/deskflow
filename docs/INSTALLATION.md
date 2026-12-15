# DeskFlow – Installation und Start

Voraussetzung ist Python 3.13 unter Windows. Führe die folgenden Befehle in PowerShell im Hauptverzeichnis des Repositorys aus. Wenn dort bereits eine virtuelle Umgebung mit Python 3.13 vorhanden ist, entfällt der erste Befehl.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m deskflow
```

PySide6 (ab 6.8 bis unter 7) wird über das Projekt installiert. SQLite gehört zur Python-Standardbibliothek. Ein Server, Docker und Google-Zugangsdaten sind für 0.2.0 nicht erforderlich.

## Erster Start

Beim ersten Start legt DeskFlow die Datei **`deskflow.sqlite3`** im lokalen Qt-Anwendungsverzeichnis an. Unter Windows ist das üblicherweise `%LOCALAPPDATA%\DeskFlow`. Aufgaben, Termine und die Einstellung für den Demonstrationsmodus bleiben nach einem Neustart erhalten. Fenstergeometrie, Seitenleistenmodus und Darstellung speichert Qt weiterhin über `QSettings`.

Die Terminliste verwendet die lokale Uhrzeit. DeskFlow aktualisiert das Datenbankschema beim Start in einer Transaktion. Falls die Datenbank nicht geöffnet oder migriert werden kann, zeigt DeskFlow im Fenster eine Meldung und bietet einen erneuten Versuch an.

Vor einem Versionswechsel DeskFlow schließen und das lokale Datenverzeichnis geschützt sichern. Bei Startproblemen Schreibrechte und freien Speicher prüfen. Bei einem neueren Datenbankschema die passende Anwendungsversion verwenden. Die Datenbank nicht löschen.

[Bedienung](USER_MANUAL.md) · [Entwicklungsumgebung](TESTING.md)
