# DeskFlow - Produktplanung und Entwicklungsfahrplan

## 1. Produktvision

DeskFlow verbindet persönlichen Arbeitsalltag und Helpdesk mit Projekt- und Mitarbeiterverwaltung. Einzelpersonen können weiterhin lokal arbeiten. Teams sollen gemeinsame Daten über einen geschützten Server nutzen.

## 2. Technologie

Windows, Python 3.13, PySide6 und SQLite bilden die lokale Basis. Der Server verwendet FastAPI, REST und PostgreSQL. Docker Compose ist optional. WebSocket ist für den Messenger geplant.

## 3. Softwarearchitektur

Die [Architektur](ARCHITECTURE.md) trennt den Desktop-Client vom Server. Das [Sicherheitskonzept](SECURITY.md) legt Rollen und Grenzen fest.

## 4. Historische Entwicklungsmeilensteine

- 0.1.0: Oberfläche, Navigation und fiktive Übersicht
- 0.2.0: SQLite, Aufgaben, Termine, optionale Demo und sechs zusätzliche Navigationsziele mit Platzhaltern

## 5. Entwicklungsfahrplan

Die folgenden Versionen sind Planungsziele. Die Paketversion bleibt bis zu einer eigenen Versionsänderung bei 0.2.0.

### Version 0.3.0 - Mehrbenutzerarchitektur

Status: Unveröffentlichter Entwicklungsstand. Die Paketversion bleibt 0.2.0.

Zum Entwicklungsstand gehören die gemeinsame Glasoberfläche, drei Navigationsmodi und das separat geschützte Backend. Die Kontenverwaltung bleibt von der für 0.4.0 geplanten Personalverwaltung getrennt.

Der Arbeitsstand unterstützt einen vom Einzelplatz getrennten Serverbetrieb mit Konten, Rollen, Profilen, Sitzungen und Sicherheitsereignissen. PostgreSQL, lokale HTTP-Kommunikation, Zertifikatsprüfung und Windows-Anmeldeinformationsspeicher wurden geprüft. Vor der Freigabe stehen die Compose-Prüfung und das Zusammenspiel des Windows-Clients mit einem vollständigen TLS-Server aus. Tests der WebSocket- und Dateirechte folgen mit den jeweiligen Modulen.

#### Nächste Entwicklungssitzung

Die folgenden Arbeitsschritte sind offen. Ziel ist eine reproduzierbare Prüfung des Mehrbenutzerbetriebs zwischen Windows und Ubuntu Server.

1. Eine isolierte virtuelle Maschine für die Testumgebung einrichten.
2. Ubuntu Server installieren und den verwendeten Versionsstand dokumentieren.
3. Netzwerk und SSH für den Zugriff aus dem Testnetz konfigurieren.
4. Den Linux-Server absichern und die erforderlichen Zugriffsrechte prüfen.
5. Docker und Docker Compose installieren und die Compose-Konfiguration überprüfen.
6. FastAPI und PostgreSQL bereitstellen, Migrationen ausführen und fiktive Testkonten einrichten.
7. Die Windows-Desktopanwendung mit dem virtuellen Server verbinden.
8. Die durchgängige TLS-Kommunikation einschließlich Zertifikatsprüfung und Ablehnung ungültiger Zertifikate testen.
9. Eine Datensicherung erstellen, in einer getrennten Umgebung wiederherstellen und Datenbestand sowie Berechtigungen vergleichen.
10. Abschließende Sicherheits- und Integrationsprüfungen durchführen und die Ergebnisse in der [Testdokumentation](TESTING.md) festhalten.
11. Erst nach bestandenen Prüfungen und gesonderter Freigabe die Paketversion anheben und Version 0.3.0 offiziell veröffentlichen.

**Freigabebedingung für gemeinsame Mitarbeiterdaten** ist ein getesteter Mehrbenutzerbetrieb mit serverseitiger Rechteprüfung, Datenschutzkonzept, Wiederherstellung und nachgewiesenem Rechteentzug. Bis dahin ausschließlich fiktive Daten verwenden.

### Version 0.4.0 - Mitarbeiter und Teams

Status: Geplant

- Profile und Teamzuordnung einführen. Rollenabhängige Übersicht mit den jeweils verfügbaren Modulen aufbauen.

### Version 0.5.0 - Projekte und Dokumente

Status: Geplant

- Projektmitgliedschaften und Aufgaben umsetzen, danach versionierte Ablage und automatischen Rechteentzug prüfen.

### Version 0.6.0 - Kalender

Status: Geplant

- Tages-, Wochen- und Monatsansicht, Erinnerungen, Teamplanung und Änderungsverlauf ergänzen.

### Version 0.7.0 - Zeiterfassung

Status: Geplant

- Buchungen und Abwesenheiten vor Korrekturverfahren, Monatsabschluss und Export umsetzen.

### Version 0.8.0 - Messenger

Status: Geplant

- Zuerst Einzelchats mit Wiederverbindung, danach Gruppen, Projektkanäle und Anhänge absichern.

### Version 0.9.0 - Helpdesk

Status: Geplant

- Kundenstammdaten, Kontakte, Ansprechpartner und Kommunikationshistorie verwalten.
- Tickets mit automatischer Nummer, Priorität, Status, Fälligkeit, Kundenbezug, Historie, internen Notizen und Anhängen einführen.
- Benachrichtigungszentrale, Antwortvorlagen, globale Suche und Verknüpfungen zu Aufgaben vorbereiten.

### Version 0.10.0 - Gmail

Status: Geplant

- Google OAuth 2.0 mit minimalen Berechtigungen und sicherer Tokenablage einführen.
- E-Mails lesen, suchen, entwerfen, senden, beantworten und weiterleiten. Anhänge verwalten, Nachrichten Kunden zuordnen und in Aufgaben oder Tickets umwandeln.

### Version 0.11.0 - Google Calendar und Google Tasks

Status: Geplant

- Bevorstehende Termine abrufen und Erstellen, Bearbeiten sowie Löschen mit Google Calendar synchronisieren. Private Kalendergrenzen erhalten.
- Lokale und synchronisierte Aufgaben mit Prioritäten, Fälligkeiten, Status, Wiederholungen und Verweisen auf E-Mails und Tickets unterstützen.
- Konflikte, Offlinebetrieb und Kontotrennung für beide Dienste prüfen.

### Version 1.0.0 - Stabilisierung

Status: Geplant

- Installation, Aktualisierung, Sicherung und Wiederherstellung für beide Betriebsarten erproben. Berechtigungen und Barrierefreiheit prüfen.

### Nach Version 1.0.0

- Mehrere Google-Konten, Wissensdatenbank, Auswertungen und Statistiken, Automatisierungsregeln sowie optionale KI-Integration separat bewerten.

## 6. Entwicklungsprinzipien

Die folgenden Anforderungen beschreiben den geplanten Funktionsumfang. Die fachlichen Serveransichten sind Platzhalter. Konten und Berechtigungen lassen sich bereits verwalten.

### Mitarbeiter und Teams

- Mitarbeiterprofile mit Personalnummer, Abteilung, Teams, Vorgesetzten und Stellvertretern verwalten. Rollen, Berechtigungen und persönliche Einstellungen getrennt pflegen.
- Geburtstagsbenachrichtigungen nur nach freiwilliger Zustimmung anzeigen. Geburtstagsfreigabe und Sichtbarkeit sind standardmäßig aus. Alter und Geburtsjahr bleiben verborgen. Persönliche Benachrichtigungen sind individuell wählbar.

### Zeiterfassung

- Arbeitsbeginn, Ende und Pausen erfassen. Soll- und Ist-Arbeitszeit, Überstunden, Urlaub und Abwesenheiten in Monatsübersichten mit Export darstellen.
- Korrekturen beantragen und freigeben. Änderungen mit Zeitpunkt, Verantwortlichem und Begründung nachvollziehbar halten.
- Berechtigte Zeiterfassungsadministratoren erhalten eine Anwesenheitsübersicht für ihren Zuständigkeitsbereich. Persönliche Sichtbarkeit darf die erforderliche Arbeitszeitverwaltung nicht verändern.
- Arbeitszeitstatus und persönlicher Online- oder Messengerstatus bleiben unabhängig. Keine heimliche Aktivitätsüberwachung, Standortverfolgung oder Bildschirmaufzeichnung.

### Interner Messenger

- Eigenständige moderne Oberfläche mit funktionaler Orientierung an Cisco Jabber für Einzel-, Gruppen-, Team- und Projektchats.
- Online- und Beschäftigtstatus, ungelesene Nachrichten, Desktopbenachrichtigungen, Dateianhänge und Nachrichtenhistorie unterstützen. Echtzeitkommunikation über WebSocket bereitstellen.

### Teamkalender

- Persönliche Kalender sowie Team- und Projektkalender anbieten. Berechtigte Teamleiter dürfen für zugeordnete Mitarbeiter Termine erstellen.
- Betroffene über neue und geänderte Termine informieren, Änderungen nachvollziehbar protokollieren und private Einträge schützen. Google Calendar später anbinden.

### Projekte und Dokumente

- Projekte anlegen und verwalten, Mitarbeiter und Teams zuordnen und Projektleiter festlegen. Aufgaben, Termine, Meilensteine und Fortschritt je Projekt darstellen.
- Projektdateien mit Dokumentversionierung sowie getrennten Lese-, Schreib- und Verwaltungsrechten schützen. Beim Entfernen eines Mitglieds alle Projektzugriffe automatisch entziehen.

### Rollenabhängige Übersicht

- Mitarbeiteranwesenheit, freiwillig freigegebene Geburtstage, Projekte, Termine und Aufgaben nur im erlaubten Umfang anzeigen. Auch Kennzahlen und Suchtreffer unterliegen denselben Rechten.

## 7. Git-Workflow

Änderungen vor dem Commit auf private Dateien prüfen. Deutsche Commit-Nachrichten verwenden. Paketversion und Änderungsprotokoll bei einer Freigabe gemeinsam prüfen.

## 8. Risiken und Einschränkungen

Bei Netzwerkausfall können gemeinsame Änderungen verloren gehen, wenn der Client sie vorzeitig als gespeichert anzeigt. Erst nach Serverbestätigung Erfolg melden. Bei parallelen Änderungen Konflikte sichtbar machen. Vor dem Pilotbetrieb Zuständigkeiten und Aufbewahrungsfristen klären.

## 9. Abschlusskriterien

- Akzeptanzfälle und Fehlerpfade mit fiktiven Daten geprüft, Pytest und Ruff erfolgreich.
- Bestehende Daten und Einzelplatzbetrieb nach Aktualisierung erhalten.
- Bei gemeinsamen Ressourcen auch unzulässige Zugriffe und Rechteentzug getestet.
- Handbuch, Architektur und Änderungsprotokoll aktualisiert.
