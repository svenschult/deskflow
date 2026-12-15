# 🗂️ DeskFlow

<p align="center"><strong>Helpdesk und persönliche Organisation für Windows</strong></p>

---

# 🚀 Überblick

Diese deutsche Detailübersicht ergänzt die [Startseite](README.md). Version 0.2.0 ist für den Einzelplatz ausgelegt.

# ✨ Funktionen

* ✅ **Übersicht** mit bevorstehenden Terminen, offenen und überfälligen Aufgaben sowie Kennzahlen für ungelesene E-Mails und offene Tickets aus der lokalen Datenbank.
* ✅ **Aufgaben** erstellen, mit einem optionalen Fälligkeitsdatum versehen, bearbeiten, abschließen und löschen.
* ✅ **Kalender** mit einer chronologischen Liste. Lokale Termine lassen sich mit Beginn und Ende erstellen, bearbeiten und löschen.
* ✅ **Darstellung** mit hellem und dunklem Modus, abschaltbaren Animationen, einklappbarer Seitenleiste und gespeicherter Fenstergeometrie.
* ✅ **Demonstrationsmodus** mit fiktiven Beispieldaten sowie Schnellerstellung von Beispielaufgaben und Beispieltickets für die laufende Sitzung.

---

# 🏗️ Architektur

Der PySide6-Client greift im Hintergrund auf SQLite zu. [Architektur](docs/ARCHITECTURE.md) und [Sicherheitskonzept](docs/SECURITY.md) beschreiben den geplanten Ausbau.

# 📁 Projektstruktur

```text
DeskFlow/
├── src/deskflow/    Anwendung und lokale Datenhaltung
├── tests/           Datenbank- und Oberflächentests
├── docs/            Planung, Anleitungen und Screenshots
├── CHANGELOG.md     Änderungen je Version
├── LEARNINGJOURNEY.md
└── pyproject.toml   Paketversion und Abhängigkeiten
```

# 📊 Aktueller Funktionsumfang

| Bereich | Stand |
| --- | --- |
| Aufgaben und Kalender | Lokale Bearbeitung |
| E-Mails und Tickets | Lokale Kennzahlen, Detailseiten in Planung |
| Kontakte, Kundenverwaltung, Wissensdatenbank, Auswertungen | Platzhalter |
| Mitarbeiter, Teams, Zeiterfassung, Messenger, Projekte, Dokumente | Neue Platzhalter in 0.2.0 |

# 🛣️ Entwicklungsfahrplan

Vor gemeinsamen Mitarbeiterdaten stehen Anmeldung und Rollenprüfung. Der [Projektplan](docs/project_plan.md) führt alle Etappen bis zu den Google-Diensten auf.

# ⚙️ Installation

[Einrichtung](docs/INSTALLATION.md) · [Benutzerhandbuch](docs/USER_MANUAL.md) · [Tests](docs/TESTING.md)
