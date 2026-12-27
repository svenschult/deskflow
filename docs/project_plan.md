# DeskFlow – Produktziele und fachliche Anforderungen

Die [Entwicklungsroadmap](ENTWICKLUNGSROADMAP.md) legt Prioritäten, Abhängigkeiten und Abnahmen fest. Die [README](../README.md) beschreibt die verfügbaren Funktionen. Die folgenden Anforderungen enthalten keine Zusage für eine bestimmte Version.

## 1. Produktvision

DeskFlow soll den persönlichen Arbeitsalltag und den Helpdesk mit der Projekt- und Mitarbeiterverwaltung verbinden. Einzelpersonen können weiterhin lokal arbeiten. Teams sollen gemeinsame Daten über einen geschützten Server nutzen.

## 2. Technologie

Windows, Python 3.13, PySide6 und SQLite bilden die lokale Basis. Der Server verwendet FastAPI, REST und PostgreSQL. Docker Compose ist optional. WebSocket ist für den Messenger geplant.

## 3. Softwarearchitektur

Die [Architektur](ARCHITECTURE.md) trennt den Desktop-Client vom Server. Das [Sicherheitskonzept](SECURITY.md) legt Rollen und Grenzen fest.

## 4. Bisherige Entwicklung

- 0.1.0: Oberfläche, Navigation und fiktive Übersicht
- 0.2.0: SQLite, Aufgaben, Termine, optionale Demo und sechs zusätzliche Navigationsziele mit Platzhaltern
- 0.3.0 ist eine Vorabversion mit gemeinsamer Glasoberfläche, drei Navigationsmodi und separat geschütztem Backend. Der Server verwaltet Konten, Rollen, Profile, Sitzungen und Sicherheitsereignisse. Die Personalverwaltung ist geplant.

## 5. Voraussetzungen für den Betrieb

**Freigabebedingung für gemeinsame Mitarbeiterdaten** ist ein getesteter Mehrbenutzerbetrieb mit serverseitiger Rechteprüfung, Datenschutzkonzept, Wiederherstellung und nachgewiesenem Rechteentzug. Bis dahin ausschließlich fiktive Daten verwenden.

Für beide Betriebsarten sind Installation, Aktualisierung, Sicherung und Wiederherstellung zu erproben. Berechtigungen und Barrierefreiheit sind zu prüfen. Die [Roadmap](ENTWICKLUNGSROADMAP.md#p0-vor-dem-produktivbetrieb) führt die offenen Betriebsprüfungen. Frühere Versuche im [Ubuntu-Labor](DEPLOYMENT.md) ersetzen keine Abnahme des aktuellen Entwicklungsstands.

## 6. Geplante Fachfunktionen

Die zentralen Fachansichten sind Platzhalter. Die Anforderungen an gemeinsame Daten gehen über die vorhandenen lokalen Planerfunktionen hinaus.

### Mitarbeiter und Teams

- Mitarbeiterprofile mit Personalnummer, Abteilung, Teams, Vorgesetzten und Stellvertretern verwalten. Rollen, Berechtigungen und persönliche Einstellungen getrennt pflegen.
- Geburtstagsbenachrichtigungen nur nach freiwilliger Zustimmung anzeigen. Geburtstagsfreigabe und Sichtbarkeit sind standardmäßig aus. Alter und Geburtsjahr bleiben verborgen. Persönliche Benachrichtigungen sind individuell wählbar.

### Rollenabhängige Übersicht

- Mitarbeiteranwesenheit, freiwillig freigegebene Geburtstage, Projekte, Termine und Aufgaben nur im erlaubten Umfang anzeigen. Auch Kennzahlen und Suchtreffer unterliegen denselben Rechten.
- Die Übersicht zeigt nur verfügbare Module.

### Projekte und Dokumente

- Projekte anlegen und verwalten, Mitarbeiter und Teams zuordnen und Projektleiter festlegen. Aufgaben, Termine, Meilensteine und Fortschritt je Projekt darstellen.
- Projektdateien mit Dokumentversionierung sowie getrennten Lese-, Schreib- und Verwaltungsrechten schützen. Beim Entfernen eines Mitglieds alle Projektzugriffe automatisch entziehen.
- Projektmitgliedschaften und Aufgaben gemeinsam prüfen. Bei der versionierten Ablage Dateirechte und automatischen Rechteentzug testen.

### Teamkalender

- Persönliche Kalender sowie Team- und Projektkalender anbieten. Berechtigte Teamleiter dürfen für zugeordnete Mitarbeiter Termine erstellen.
- Betroffene über neue und geänderte Termine informieren, Änderungen nachvollziehbar protokollieren und private Einträge schützen. Google Calendar später anbinden.
- Tages-, Wochen- und Monatsansicht, Erinnerungen, Teamplanung und Änderungsverlauf ergänzen.

### Zeiterfassung

- Arbeitsbeginn, Ende und Pausen erfassen. Soll- und Ist-Arbeitszeit, Überstunden, Urlaub und Abwesenheiten in Monatsübersichten mit Export darstellen.
- Korrekturen beantragen und freigeben. Änderungen mit Zeitpunkt, Verantwortlichem und Begründung nachvollziehbar halten.
- Berechtigte Zeiterfassungsadministratoren erhalten eine Anwesenheitsübersicht für ihren Zuständigkeitsbereich. Persönliche Sichtbarkeit darf die erforderliche Arbeitszeitverwaltung nicht verändern.
- Arbeitszeitstatus und persönlicher Online- oder Messengerstatus bleiben unabhängig. Keine heimliche Aktivitätsüberwachung, Standortverfolgung oder Bildschirmaufzeichnung.
- Buchungen und Abwesenheiten bilden die Grundlage für Korrekturverfahren, Monatsabschluss und Export.

### Interner Messenger

- Eigenständige Oberfläche mit funktionaler Orientierung an Cisco Jabber für Einzel-, Gruppen-, Team- und Projektchats.
- Online- und Beschäftigtstatus, ungelesene Nachrichten, Desktopbenachrichtigungen, Dateianhänge und Nachrichtenhistorie unterstützen. Echtzeitkommunikation über WebSocket bereitstellen.
- WebSocket-Verbindung und Wiederverbindung für Einzelchats prüfen. Gruppen, Projektkanäle und Anhänge gesondert absichern.

### Helpdesk

- Kundenstammdaten, Kontakte, Ansprechpartner und Kommunikationshistorie verwalten.
- Tickets mit automatischer Nummer, Priorität, Status, Fälligkeit, Kundenbezug, Historie, internen Notizen und Anhängen einführen.
- Benachrichtigungszentrale, Antwortvorlagen, globale Suche und Verknüpfungen zu Aufgaben vorbereiten.

### Gmail

- Google OAuth 2.0 mit minimalen Berechtigungen und sicherer Tokenablage einführen.
- E-Mails lesen, suchen, entwerfen, senden, beantworten und weiterleiten. Anhänge verwalten, Nachrichten Kunden zuordnen und in Aufgaben oder Tickets umwandeln.

### Google Calendar und Google Tasks

- Bevorstehende Termine abrufen und Erstellen, Bearbeiten sowie Löschen mit Google Calendar synchronisieren. Private Kalendergrenzen erhalten.
- Lokale und synchronisierte Aufgaben mit Prioritäten, Fälligkeiten, Status, Wiederholungen und Verweisen auf E-Mails und Tickets unterstützen.
- Konflikte, Offlinebetrieb und Kontotrennung für beide Dienste prüfen.

### Weitere Optionen

- Mehrere Google-Konten, Wissensdatenbank, Auswertungen und Statistiken, Automatisierungsregeln sowie optionale KI-Integration separat bewerten.

## 7. Git-Workflow

Änderungen vor dem Commit auf private Dateien prüfen. Deutsche Commit-Nachrichten verwenden. Paketversion und Änderungsprotokoll bei einer Freigabe gemeinsam prüfen.

## 8. Risiken und Einschränkungen

Bei Netzwerkausfall können gemeinsame Änderungen verloren gehen, wenn der Client sie vorzeitig als gespeichert anzeigt. Erst nach Serverbestätigung Erfolg melden. Bei parallelen Änderungen Konflikte sichtbar machen. Vor dem Pilotbetrieb Zuständigkeiten und Aufbewahrungsfristen klären.

## 9. Abschlusskriterien

- Akzeptanzfälle und Fehlerpfade mit fiktiven Daten geprüft, Pytest und Ruff erfolgreich.
- Bestehende Daten und Einzelplatzbetrieb nach Aktualisierung erhalten.
- Bei gemeinsamen Ressourcen auch unzulässige Zugriffe und Rechteentzug getestet.
- Handbuch, Architektur und Änderungsprotokoll aktualisiert.
