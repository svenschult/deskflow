# Änderungsprotokoll

## v0.4.0 – Regulärer Portfolio-Release

Gegenüber `v0.4.0-dev.1` ändern sich nur Paketversion und Dokumentation. Die folgenden Änderungen beziehen sich auf den Vergleich mit v0.3.0.

Nur für isolierte Tests mit fiktiven Daten. Die [Freigabegrenzen](docs/RELEASE_VORBEREITUNG.md) gelten weiterhin.

- Im lokalen Kalender lässt sich die Terminliste nach „Alle“, „Heute“, „Zukünftig“ und „Vergangen“ filtern. Mehrtägige Termine erscheinen unter „Heute“, solange sie den heutigen Tag berühren und über seinen Beginn hinausreichen.
- Die lokale Aufgabenliste startet mit „Alle“. „Offen“ schließt Aufgaben ohne Fälligkeit ein. „Überfällig“ zeigt nur offene Aufgaben mit Fälligkeit vor heute. „Erledigt“ zeigt abgeschlossene Aufgaben. Die Kennzahlen der Übersicht bleiben beim Filtern unverändert.
- Der isolierte Inventarprüfer kann künstliche Nutzdaten im Arbeitsspeicher mit den Größen und Prüfsummen im Manifest vergleichen (P0.2c).
- Ein fehlgeschlagener Paketbau lässt das bisherige Serverarchiv bis zum erfolgreichen Austausch unverändert (P0.4d).
- Bei Aufgaben und Terminen bleiben zu lange Titel zur Korrektur im Dialog. Bisher konnte der Planer sie unbemerkt gekürzt speichern.
- Die Testdokumentation beschreibt den Abgleich des Wheels und der installierten Dateien mit dem Quellstand (P0.4c).
- Neue Clienttests prüfen zulässige Serveradressen, Einstellungen der Zertifikatsprüfung, Weiterleitungen und Fehlermeldungen im Verbindungsdialog (P0.4b).
- Der Starttest prüft aus einem fremden Arbeitsverzeichnis, welchen Quellstand und welchen lokalen Datenpfad DeskFlow verwendet (P0.4a).
- Ein Desktoptest prüft korrigierte Titel, den Erledigungsstatus und die Folgen abgebrochener und bestätigter Löschungen nach dem Neustart (P0.3f).
- Die lokale Ticketübersicht lädt nur Nummer, Titel und Status. Verknüpfungen zu Kunden, Kontakten und E-Mails bleiben gespeichert (P0.3e).
- Die lokale E-Mail-Übersicht lädt keine Nachrichtentexte oder externen Kennungen mehr. Gespeicherte Inhalte bleiben unverändert (P0.3d).
- Die Datenschutzmatrix trennt nutzbare Funktionen von vorbereiteten Tabellen und benennt offene Entscheidungen zu Auskunft, Löschung und Wiederherstellung (P0.3c).
- Bei unerwarteten Fehlern vor Beginn der HTTP-Antwort gibt die API eine neutrale Fehlermeldung zurück. Die Middleware protokolliert dabei keine Ausnahmetexte oder Eingaben (P0.3b).
- Servertests prüfen bei zehn Verwaltungsoperationen, dass abgelehnte Anfragen keine fremden Daten zurückgeben und die geprüften Tabellen unverändert lassen (P0.3a).
- Beim Wechsel zwischen Rollen fragt DeskFlow vor dem Verwerfen geänderter Berechtigungen nach. Abbrechen erhält die bisherige Auswahl und den Entwurf (DF-009).
- Ein isolierter Prototyp vergleicht synthetische Quellenlisten und Sicherungsmanifeste. Er erkennt fehlende Bestandteile, doppelte Einträge und unzulässige Größen oder Namen.
- Vor dem Verlassen des Backends lassen sich ungespeicherte Rollen- und Serveränderungen prüfen und verwerfen. Eine Sicherheitssperre schließt auch die offene Rückfrage (DF-008).

- Nach einem Verbindungsabbruch, einem Serverfehler oder einer unlesbaren Antwort beim Speichern bleibt der Hinweis auf den unklaren Ausgang neben dem Status der Abmeldung oder Backend-Sperre sichtbar (DF-007).
- Die Anmeldung bleibt bei einem Schreibfehler oder einer fehlgeschlagenen ersten Leseprüfung im Anmeldespeicher gesperrt. DeskFlow versucht, die soeben erstellte Sitzung auf dem Server zu beenden (DF-004).
- Auch bei Löschfehlern erlischt der lokale Zugriff einschließlich der Backend-Freigabe. DeskFlow meldet einen unbestätigten Serverwiderruf und eine ausstehende lokale Bereinigung getrennt (DF-005).
- Ein fehlendes oder unlesbares Sitzungstoken und eine abgelaufene Sitzung sperren beide Fenster. Verspätete Antworten öffnen die geschützte Ansicht nicht erneut (DF-006).

## Version 0.3.0 (Vorabversion vom 16. Dezember 2026)

- [DF-003](KNOWN_ISSUES.md#df-003) behoben. Die Rückkehr aus dem Backend aktiviert den bisherigen Arbeitsbereich und sperrt den administrativen Zugang. Die persönliche Sitzung bleibt bestehen.
- Gemeinsames Glasdesign, neues Programmsymbol und drei gespeicherte Navigationsmodi eingeführt.
- Administration aus dem persönlichen Bereich in ein separates Backend mit eigener Anmeldung verlegt. Sitzungen können dort widerrufen werden.
- Servermigration `0002` ergänzt getrennte Passwortprüfwerte und befristete administrative Freigaben. Vor dem Serverstart die [Installation](docs/INSTALLATION.md) beachten.
- [Ubuntu-Labor](docs/DEPLOYMENT.md) mit Nginx, FastAPI und PostgreSQL 18 bereitgestellt. Zertifikatsprüfung, getrennte Datenbankrollen, Sicherung und Wiederherstellung im Testbetrieb geprüft.

### Hinzugefügt

- Getrenntes Serverfenster, Betriebsartenauswahl, Verbindungstest, Profil und Passwortänderung.
- REST-API unter `/api/v1`, PostgreSQL-Migration, lokale Compose-Konfiguration und Ersteinrichtung über die Konsole.
- Konto-, Rollen- und Serververwaltung, Sicherheitsprotokoll, Sitzungswiderruf und Anmeldedrosselung.
- Tests für den Betriebsartenwechsel, Zugriffskontrolle, Verbindungsfehler und PostgreSQL sowie reproduzierbare Demoaufnahmen.

### Geändert

- Die Projektübersicht und die Abbildungen sind in der zentralen README zusammengeführt. Die Paketversion wurde auf 0.3.0 angehoben.

### Behoben

- [DF-001](KNOWN_ISSUES.md#df-001) betrifft die Hintergrundfarbe der Navigation.
- [DF-002](KNOWN_ISSUES.md#df-002) betrifft eine lokal verbliebene Demo-Datei. Der ursprüngliche Sperrinhaber bleibt unbekannt.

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

## Version 0.1.0

### Hinzugefügt

- Startfähige Qt-Anwendung mit responsiver Übersicht, SVG-Symbolen, Suche, Schnellerstellung fiktiver Einträge, Einstellungen und abschaltbaren Animationen.
