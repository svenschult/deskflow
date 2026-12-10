# DeskFlow

DeskFlow ist ein Portfolio-Projekt für eine deutschsprachige Windows-Desktopanwendung, die Helpdesk und persönliche Organisation verbindet. **Version 0.1.0** demonstriert die Oberfläche und zentrale Bedienabläufe mit fiktiven Beispieldaten. Die Demo läuft ohne Google-Konto.

![DeskFlow-Übersicht mit fiktiven Beispieldaten](docs/uebersicht.png)

[Übersicht im dunklen Darstellungsmodus](docs/uebersicht-dunkel.png)

## Funktionsumfang von 0.1.0

- **Übersicht** mit anpassbarem Layout, Tageszusammenfassung, bevorstehenden Terminen, offenen Aufgaben, ungelesenen E-Mails und offenen Tickets aus dem Beispieldatensatz.
- **Navigation und Suche** mit einklappbarer Seitenleiste, Schnellzugriffen und Suche nach Bereichen und Beispieldaten.
- **Schnellerstellung** von Beispielaufgaben und Beispieltickets mit Bestätigung und Benachrichtigungsverlauf für die laufende Sitzung.
- **Darstellung** mit hellem und dunklem Modus, abschaltbaren Animationen und lokal gespeicherten Oberflächeneinstellungen.

## Installation und Start

Voraussetzung ist Python 3.13 unter Windows. Führe die folgenden Befehle in PowerShell im Hauptverzeichnis des Repositorys aus. Wenn dort bereits eine virtuelle Umgebung mit Python 3.13 vorhanden ist, entfällt der erste Befehl.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m deskflow
```

## Kurzanleitung

- Öffne über die Kennzahlen und Schnellzugriffe in der **Übersicht** den jeweiligen Bereich.
- **Strg + K** setzt den Fokus in die globale Suche. Sie findet Bereiche und fiktive Einträge. Ein Treffer öffnet den zugehörigen Bereich.
- Über das Seitensymbol klappst du die Navigation ein oder aus. Schaltflächen bleiben auch im kompakten Modus per Tastatur erreichbar.
- Wähle **Erstellen**, gib einen Titel für eine Beispielaufgabe oder ein Beispielticket ein und bestätige den Dialog. Über das Glockensymbol lässt sich die Bestätigung später in derselben Sitzung erneut ansehen. Beim Beenden verfallen die erstellten Einträge und Benachrichtigungen.
- Im Profilmenü **Sven** und in den **Einstellungen** kannst du das Farbschema wechseln und Animationen vollständig abschalten. Fenstergeometrie, Seitenleistenmodus und Darstellungseinstellungen werden lokal gespeichert.

## Fahrplan

E-Mails, Tickets, Kalender, Aufgaben, Kontakte, Kundenverwaltung, Wissensdatenbank und Auswertungen sind in 0.1.0 als Platzhalter in der Navigation sichtbar.

- Lokale Datenhaltung mit SQLite sowie Verwaltung von Tickets, Aufgaben, Kontakten und Kunden.
- Anbindung an Gmail, Google Calendar und Google Tasks.
- Wissensdatenbank und Auswertungen.

## Architektur

Der Einstiegspunkt in `src/deskflow/app.py` initialisiert Qt. `window.py` koordiniert Navigation, Suche und lokale Einstellungen. `overview.py` und `views.py` definieren Ansichten und Dialoge. `theme.py` bündelt Designwerte, `icons.py` rendert die SVG-Symbole, `motion.py` steuert Übergänge und `components.py` stellt wiederverwendbare Bedienelemente bereit. `demo.py` liefert die fiktiven Datensätze.

## Tests und Codequalität

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

## Änderungsprotokoll

- **0.1.0** · Startfähige Qt-Anwendung mit responsiver Übersicht, SVG-Symbolen, globaler Suche, Schnellerstellung für fiktive Einträge, Einstellungen und abschaltbaren Animationen.

## Weiterverwendung des Quellcodes

Für die Weiterverwendung des Quellcodes von DeskFlow wird derzeit keine Lizenz erteilt.
