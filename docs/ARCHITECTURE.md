# DeskFlow – Architektur

## Einzelplatzbetrieb in Version 0.2.0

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

Die elf Tabellen umfassen Profile, Einstellungen, E-Mails, Termine, Aufgaben, Kunden, Kontakte, Tickets, interne Notizen, Benachrichtigungen und Synchronisationsstatus. Das Schema bereitet spätere Module vor. Die sechs neuen Navigationsziele verwenden die vorhandene Platzhalteransicht und benötigen keine Migration.

---

## Geplante Erweiterung

```text
                 PySide6-Client
                       │
              Anwendungsdienste
              ┌────────┴─────────┐
         lokaler Zugriff     REST über HTTPS / WebSocket über WSS
              │                 │
            SQLite         Server (Option FastAPI)
                                │
                    Identität und Rechteprüfung
                                │
                         Fachdienste
                         ├── PostgreSQL
                         └── geschützter Dateispeicher
```

1. **Zugriffe trennen.** Aufgaben und Termine hinter gemeinsamen Schnittstellen kapseln. Der lokale Adapter behält SQLite und die bestehenden Migrationen. Ein Wechsel des Betriebsmodus überträgt keine persönlichen Daten automatisch.
2. **Server erproben.** Zuerst mit fiktiven Konten Anmeldung, Rollen und eine geschützte REST-Ressource umsetzen. Der Client erhält keine Datenbankzugänge. Netzwerkzugriffe laufen außerhalb des GUI-Threads.
3. **Gemeinsame Daten einführen.** PostgreSQL führt die gemeinsamen Datensätze. Änderungen mit Versionsprüfung gegen unbeabsichtigtes Überschreiben absichern. Bei Verbindungsverlust gemeinsame Schreibvorgänge als fehlgeschlagen anzeigen. Lokale Daten bleiben unabhängig verfügbar.
4. **Ereignisse ergänzen.** REST liefert Listen und Historien. WebSocket verteilt autorisierte Nachrichten und Änderungen. Nach Verbindungsabbruch verpasste Ereignisse anhand der letzten bestätigten ID nachladen und Duplikate verwerfen.
5. **Betrieb vorbereiten.** PostgreSQL-Migrationen getrennt von SQLite versionieren. Aktualisierungen und Wiederherstellung mit Testbeständen prüfen. Optional Server per Docker bereitstellen, Daten und Dateien dauerhaft außerhalb des Containers halten und Geheimnisse zur Laufzeit übergeben.

Die [Zugriffsregeln](SECURITY.md) gelten vor jeder Ausgabe gemeinsamer Daten. Die Auswahl von Server, Identitätsdienst und Dateispeicher ist offen.
