# Änderungsprotokoll

## Version 0.2.0

### Hinzugefügt

- SQLite mit versionierten Migrationen und Hintergrundzugriff.
- Dauerhafte Aufgaben und Termine, lokale Übersicht und optionaler Demonstrationsmodus.
- Tests für Neustarts, Datenbankfehler, Migrationen und Bedienabläufe.
- Mitarbeiter, Teams, Zeiterfassung, Messenger, Projekte und Dokumente als durchsuchbare Platzhalter mit eigenen SVG-Symbolen.
- Test für die Navigation bei minimaler Fenstergröße.
- Projektplan, Lernhistorie, Architektur, Sicherheitskonzept, Installationsanleitung, Handbuch und Testdokumentation.

### Geändert

- Die Seitenleiste lässt sich bei geringer Höhe scrollen. Einstellungen bleiben erreichbar.
- Die Screenshots zeigen die aktuelle Übersicht mit fiktiven Daten in beiden Darstellungsmodi.

### Behoben

- Bei der [Screenshot-Erstellung für die Veröffentlichung](LEARNINGJOURNEY.md) prüfte das Aufnahmeskript den geladenen Demodatenstand vor der Aufnahme und wartete vor der Bereinigung auf die Hintergrundaufträge. Damit gelang die Aufnahme nach dem zuvor verfrühten Zugriff auf den Datenstand.

---

## Version 0.1.0

### Hinzugefügt

- Startfähige Qt-Anwendung mit responsiver Übersicht, SVG-Symbolen, Suche, Schnellerstellung fiktiver Einträge, Einstellungen und abschaltbaren Animationen.
