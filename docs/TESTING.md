# DeskFlow – Tests und Codequalität

Im Projektverzeichnis nach der [Installation](INSTALLATION.md) ausführen. Die Entwicklungsabhängigkeiten umfassen Pytest und Ruff.

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

## Prüfbereiche

| Datei | Erwartetes Verhalten |
| --- | --- |
| `tests/test_database.py` | Daten überstehen Neustarts und Migrationen. Fehler setzen die Transaktion zurück. Neuere Schemata bleiben unverändert. Externe IDs bleiben je Konto und Sammlung getrennt. |
| `tests/test_deskflow.py` | Anwendung startet mit Testdaten. Aufgaben, Termine, Suche, Demo, Darstellung und Übergänge funktionieren. Alle 16 Ziele sind registriert. Die sechs neuen Seiten zeigen „In Planung“ und scrollen bei kleiner Fensterhöhe in den sichtbaren Bereich. |

## Ergänzende manuelle Prüfung

1. Im Demonstrationsmodus das Fenster verkleinern. Mit Mausrad und Tastatur bis zu Dokumente navigieren und die Einstellungen öffnen.
2. In beiden Farbschemata die Seitenleiste einklappen. Symbole, Fokus und Beschriftungen prüfen.
3. Animationen während eines Übergangs ausschalten. Der Zielzustand soll sofort sichtbar sein.

## Geplante Prüfungen

Nur fiktive Daten und simulierte API-Antworten verwenden. Für Google fehlendes Netz, widerrufene Zustimmung und doppelte Synchronisation prüfen. Vor Mehrbenutzerbetrieb die [Zugriffsregeln](SECURITY.md) mit erlaubten und abgelehnten Anfragen testen, einschließlich laufender Chats und alter Dateilinks nach Rechteentzug.
