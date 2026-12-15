# 🗂️ DeskFlow

<p align="center"><strong>Helpdesk und persönliche Organisation für Windows</strong></p>

---

# 🚀 Überblick

DeskFlow ist ein Portfolio-Projekt für eine deutschsprachige Windows-Desktopanwendung, die Helpdesk und persönliche Organisation verbindet. **Version 0.2.0** verwaltet lokale Aufgaben und Termine in einer SQLite-Datenbank. Der optionale Demonstrationsmodus zeigt die Oberfläche mit fiktiven Beispieldaten.

![DeskFlow 0.2.0 – Demoansicht mit fiktiven Daten](docs/uebersicht.png)

[Demo im dunklen Modus](docs/uebersicht-dunkel.png) · [Deutsche Funktionsübersicht](README_DE.md)

---

# ✨ Funktionen

* ✅ Aufgaben mit optionaler Fälligkeit erstellen, bearbeiten, abschließen und löschen.
* ✅ Lokale Termine verwalten und anstehende Arbeit in der Übersicht sehen.
* ✅ Hellen oder dunklen Modus wählen, Animationen abschalten und die Seitenleiste einklappen.

**Neu in 0.2.0** sind sechs durchsuchbare Platzhalter für Mitarbeiter, Teams, Zeiterfassung, Messenger, Projekte und Dokumente.

# 🛣️ Entwicklungsfahrplan

DeskFlow soll zu einer modularen Helpdesk-, Organisations-, Projekt- und Mitarbeiterplattform wachsen. Der [Projektplan mit Versionszielen](docs/project_plan.md) priorisiert Mehrbenutzerbetrieb und Rollenprüfung vor gemeinsamen Mitarbeiterdaten. Server und Google-Anbindungen sind geplant.

# ⚙️ Installation

Voraussetzung ist Python 3.13 unter Windows. Führe die folgenden Befehle in PowerShell im Hauptverzeichnis des Repositorys aus. Wenn dort bereits eine virtuelle Umgebung mit Python 3.13 vorhanden ist, entfällt der erste Befehl.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m deskflow
```

---

# 📚 Dokumentation

* [Installation und Datenablage](docs/INSTALLATION.md) · [Benutzerhandbuch](docs/USER_MANUAL.md)
* [Architektur](docs/ARCHITECTURE.md) · [Sicherheitskonzept](docs/SECURITY.md) · [Tests](docs/TESTING.md)
* [Änderungsprotokoll](CHANGELOG.md) · [Lern- und Entwicklungsdokumentation](LEARNINGJOURNEY.md)
* [Bekannte Fehler und geplante Behebungen](KNOWN_ISSUES.md)

## Weiterverwendung des Quellcodes

Für die Weiterverwendung des Quellcodes von DeskFlow wird derzeit keine Lizenz erteilt.
