# Entwicklungsroadmap für DeskFlow

Ursprünglicher Prüfstand vom 26. Dezember 2026 für Version 0.3.0, Commit `7b38912175bf783d3daea79e00afd81f0fe4c5ac`. Der lokale Hauptzweig und die gespeicherte Referenz `origin/main` stimmen überein. Git meldete auch bei vollständiger Anzeige unversionierter Dateien keine Änderungen. Beim ursprünglichen Audit fand kein Abgleich mit GitHub statt.

## Prioritäten und Freigaben

Diese Roadmap legt die Reihenfolge und die Abnahmekriterien fest. Der [Projektplan](project_plan.md) sammelt die fachlichen Anforderungen. Der aktuelle Entwicklungsstand auf Basis von `e05e43b` bleibt auf fiktive Testdaten beschränkt. Die Teilnachweise in P0 ersetzen keine Betriebsfreigabe. Vor produktiver Nutzung müssen alle P0-Nachweise vorliegen. Grundlegende Architekturentscheidungen, Übernahme nach main und jede Veröffentlichung erfordern jeweils Svens Freigabe.

## Was heute funktioniert

Pfade ohne Verzeichnisangabe beziehen sich auf `src/deskflow/`.

| Bereich | Befund und Fundstelle | Grenze |
| --- | --- | --- |
| Windows-Desktop | `app.py:11–44` startet PySide6 und wählt über QSettings das Fenster. `window.py:480–528` führt Datenbankarbeit im Hintergrund aus. `theme.py`, `motion.py` und `navigation.py` trennen Gestaltung, Übergänge und Navigation. | Der Wechsel öffnet eine andere Betriebsart. Der Demonstrationsmodus blendet eigene Daten aus und bildet keine Zugriffsgrenze. |
| Einzelplatz | `database.py:32–152` behandelt Transaktionen, Sperren, Einstellungen, Aufgaben einschließlich Abschluss und Termine. `planner.py` enthält Bearbeitungs- und Löschdialoge. SQLite liegt im lokalen Anwendungsbereich. | `models.py` und `migrations.py:31–63` enthalten auch Fachmodelle und Tabellen für spätere Funktionen. Ein Eintrag für den Synchronisierungsstatus bewirkt keinen Datenaustausch. |
| Server | `server/api.py:86–313` bietet Status, Anmeldung, Profil, Passwort, Konten, Rollen, Konfiguration und Sicherheitsereignisse. PostgreSQL hat eigene Migrationen unter `server_migrations/versions/`. | Keine gemeinsame Aufgaben- oder Terminverwaltung und kein automatischer Abgleich mit SQLite. Die beiden Datenbestände getrennt sichern. |
| Anmeldung und Verwaltung | `server/security.py:114–184` prüft Anmeldung, Ablauf, Kontostatus und Rechte. `server/backend.py:38–55` bindet die zusätzliche Freigabe an die Sitzung und prüft Inaktivität. `backend.py:394–482` und `account_views.py` bedienen die Verwaltung. | Mehrere Rollen und der Katalog in `permissions.py` sind vorhanden. `allowed_scope` allein belegt keine wirksame Objektprüfung mit echten Fachzuordnungen. |
| Fachmodule | `window.py:549–609`, `demo.py`, `permissions.py` und der API-Umfang trennen Beispieldaten, Berechtigungen und nutzbare Funktionen. | Konten ersetzen keine Personalakten. Teams, Projekte, Dokumentversionen, Zeiterfassung, WebSocket-Chat, produktiver Helpdesk, Gmail, Google-Abgleich und Android sind geplant. |
| Betrieb | `pyproject.toml` verlangt Python 3.13 und trennt Server- und Entwicklungsabhängigkeiten. Die Compose-Datei im Stamm startet die Datenbank, `deployment/compose.yaml` enthält zusätzlich Migration, API und Proxy. | Die [Laborbeschreibung](DEPLOYMENT.md) dokumentiert frühere Versuche. Den Wiederanlauf nach vollständigem Verlust des Hosts muss der Betrieb noch nachweisen. |

## P0 vor dem Produktivbetrieb

### P0.1 Sitzungen auch bei Speicher- und Netzfehlern beenden

**Teilweise umgesetzt und mit Attrappen geprüft.** Der Prüfstand 0.3.0 bleibt die Grundlage für den Vergleich. Die folgenden Änderungen betreffen den Entwicklungszweig `fix/sitzungssicherheit`.

1. DF-004 und DF-005 in `client.py` betreffen Schreiben und Löschen im Anmeldespeicher. Der Client versucht nach einem Schreibfehler oder fehlgeschlagener erster Leseprüfung den Widerruf mit dem gerade erhaltenen Token. Er sperrt die Sitzung vor dem Löschen und meldet eine ausstehende Bereinigung.
2. DF-006 betrifft ein fehlendes oder nicht lesbares Token während der Arbeit. Desktop und Backend verlieren gemeinsam den Zugriff. Ohne lesbares Token bleibt der Serverwiderruf unbestätigt. Bei abgelaufener Sitzung führt eine Serverantwort mit Status 401 zur lokalen Sperre.
3. `tests/test_remote.py` prüft die Fehlerzustände, das Schließen der Verwaltung, verworfene verspätete Antworten und die Abschirmung sensibler Fehlerdetails. Offen bleiben die Prüfung mit dem Windows-Anmeldespeicher in einer isolierten Testumgebung und die Bereinigung nach einem Neustart.

**P0.1b ist teilweise geprüft.** Die Tests für [DF-007](../KNOWN_ISSUES.md) decken die erneute Verbindungsprüfung, unterbrochene Schreibanfragen, Serverfehler, ungültige Antwortformate und die gemeinsame Anzeige von Fehler und Sperrstatus auch bei Sitzungsverlust ab. Der lokale Aufgaben-Editor behält den Entwurf bei einem simulierten Fehler vor dem Schreiben. Die Sitzungsübersicht mit gezieltem Widerruf bleibt offen.

**P0.1c ist mit simulierten Antworten geprüft.** DF-008 trennt freiwilliges Verlassen von der sofortigen Sicherheitssperre. Die Rückfrage schützt geänderte Rollenrechte und Servereinstellungen beim Verlassen der Verwaltung oder beim Wechsel zur Backend-Übersicht. Sicherheitsereignisse schließen offene Dialoge ohne Aufschub. Eine Wiederherstellung verworfener Entwürfe ist nicht vorgesehen.

**Abnahme** bei Ausfall des Speichers, Verbindungsabbruch und abgelaufener Sitzung. Die Oberfläche bleibt bedienbar, geschützte Ansichten schließen, keine Folgeanfrage verwendet alte Rechte. Bestätigter Widerruf führt serverseitig zur Ablehnung. Bei fehlender Bestätigung sieht der Nutzer einen eindeutigen Hinweis. Testprotokolle enthalten keine Token oder Nutzinhalte.

**P0.1d ist mit simulierten Antworten geprüft.** Die Rückfrage schützt auch den direkten Wechsel zwischen Rollen (DF-009). Die Tests prüfen die Zuordnung einer späteren Speicherung zur ursprünglichen Rolle und das sofortige Sperren bei offener Rückfrage.

### P0.2 Verschlüsselte Komplettsicherung und Wiederanlauf

**P0.2a liegt als [technisches Konzept](SICHERUNGSKONZEPT.md) vor.** Werkzeugwahl, Aufbewahrung und Zeitvorgaben sind Vorschläge. [P0.2b](SICHERUNGSKONZEPT.md#p02b-im-isolierten-versuch) prüft synthetische Soll-Listen und Manifestangaben im Arbeitsspeicher. Der [Teilversuch P0.2c](SICHERUNGSKONZEPT.md#p02c--synthetischer-inhaltsabgleich) vergleicht zusätzlich Länge und SHA-256 künstlicher Nutzdaten je Quelle. Für den verschlüsselten Paketversuch stehen Werkzeug- und Integrationsfreigabe aus. Die verschlüsselte Sicherung und der unabhängige Wiederanlauf sind noch nicht umgesetzt oder abgenommen.

`deployment/backup.sh:5–11` erstellt einen PostgreSQL-Dump mit restriktiven Dateirechten und prüft dessen Inhaltsverzeichnis. Eine Verschlüsselung ist im Skript nicht vorgesehen. `deployment/restore.sh:7–14` erzeugt eine getrennte Datenbank im selben Dienst und zählt ausgewählte Datensätze. Beide Schritte lassen den Verlust des gesamten Systems und die Wiederherstellung lokaler Daten offen.

1. Betrieb und Fachverantwortliche erfassen pro Speicherort Eigentümer, Schutzbedarf, Sicherungsintervall, Aufbewahrung, zulässigen Datenverlust und maximale Ausfallzeit. Jede neue Datenart erweitert vor ihrer Freigabe dieses Verzeichnis.
2. Konsistente SQLite-Sicherungen je Arbeitsplatz, QSettings, PostgreSQL einschließlich Konten, Rollen, Sicherheitsereignissen und Konfiguration sowie künftig Anhänge, Dokumentversionen, Nachrichten und Abgleichstände erfassen. Schema, Paketversion, Abhängigkeiten und Wiederanlaufanleitung mitführen. Flüchtige Sitzungen und Backend-Freigaben wie bisher ausschließen. Nach Wiederherstellung neue Anmeldung verlangen. Erforderliche Betriebsgeheimnisse getrennt geschützt hinterlegen und ihre Wiederbeschaffung testen.
3. Eine etablierte, gepflegte Bibliothek oder Sicherungslösung mit authentifizierter Verschlüsselung auswählen und vor zusätzlichen Abhängigkeiten freigeben lassen. Keine Eigenentwicklung der Kryptografie. Daten und versioniertes Inhaltsverzeichnis vor der Ablage verschlüsseln, keine Klartextreste hinterlassen. Schlüssel getrennt verwahren, Vertretung, Wechsel und Verlustfall üben. Eine externe, räumlich getrennte und offline verfügbare verschlüsselte Kopie gegen Überschreiben schützen. Aufbewahrung und Zuständigkeiten dafür dokumentieren. Keine automatische Cloud-Übertragung.
4. Ausschließlich in einer leeren, vom Ausgangssystem getrennten Testumgebung wiederherstellen. Vor dem Import Integrität und Version prüfen. Erst Datenbanken und Dateien, dann Einstellungen und Anwendung aufbauen. Löschentscheidungen seit dem Sicherungszeitpunkt vor der Freigabe erneut anwenden.

**Abnahme** mit synthetischem Referenzbestand. Anzahl, Beziehungen, Dateiprüfsummen, Rollen, Termine und Aufgaben stimmen nach Neustart überein. Alte Sitzungen bleiben ungültig. Falscher Schlüssel, beschädigtes Archiv, fehlende Datei und voller Datenträger führen zum verständlichen Abbruch ohne Überschreiben. Zeiten und Datenverlust liegen innerhalb der vorab vereinbarten Grenzen. Wiederholungsprüfung nach Schemawechsel und in festgelegten Intervallen protokollieren.

### P0.3 Datenschutz und Rechte je Verarbeitung

**P0.3a im lokalen Test geprüft.** In `tests/test_server.py` prüfen `test_user_lifecycle` und `test_admin_revocation` über FastAPI zehn Verwaltungsoperationen. Dazu gehören Konten auflisten, anlegen und bearbeiten, Sitzungen widerrufen, Kennwörter zurücksetzen, Rollen und Konfiguration lesen und ändern sowie das Audit lesen.

- HTTP 403 bei Mitarbeiter- und Teamleiterrolle zusammen, nach Neuanmeldung als Mitarbeiter sowie bei fehlender oder gesperrter Backend-Freigabe trotz gültiger Administratorsitzung.
- HTTP 401 für die alte Sitzung nach Entzug der Administratorrolle, Kontodeaktivierung oder Sitzungswiderruf. Die Neuanmeldung am deaktivierten Konto scheitert ebenfalls.
- Jede Ablehnung liefert im Antwortkörper nur die erwartete Fehlermeldung. Der Test vergleicht danach Konten, Mitgliedschaften, Rollen, Konfiguration, Sitzungen, Backend-Freigaben, Backend-Zugangsdaten und Audit mit dem Ausgangsstand.

Der Nachweis gilt für synthetische Daten in temporärem SQLite. PostgreSQL, gleichzeitige Rechteänderungen und fachliche Zugriffe auf einzelne Kundendatensätze bleiben offen.

**P0.3b – Protokollschutz.** `test_audit_privacy` prüft in `tests/test_server.py` erfolgreiche und fehlgeschlagene Anmeldungen, Backend-Freigabe, Profiländerung, ungültige Eingaben und den verweigerten Audit-Zugriff nach Sperre. In den geprüften Fehlerantworten, Audit-Daten und erfassten Python-Protokollen erschienen weder die markierten Eingaben noch Kennwörter, Sitzungstoken oder Freigabewerte. Erfolgreiche Anmeldungen liefern das jeweilige Geheimnis bestimmungsgemäß an den Client.

Bei einer simulierten unerwarteten Ausnahme erreichte der Fehlertext samt Testkennwort die ASGI-Grenze. Die HTTP-Middleware antwortet jetzt vor Beginn der Antwort mit einer neutralen Meldung (500) und protokolliert nur einen festen Fehlerhinweis. Der simulierte Datenbankfehler behält die bisherige Antwort (503). `test_internal_error` prüft auch den Transaktionsabbruch.

Audit-Einträge enthalten ID, Zeitpunkt, Ereignis und gegebenenfalls handelnde und betroffene Konto-ID. Diese Bezüge bleiben personenbezogen. Der Betreiber muss Zweck und Rechtsgrundlage, Leserechte, Auswertung, Schutz vor Änderungen, Aufbewahrung und Löschverfahren einschließlich Sicherungen festlegen und nachweisen. P0.3b legt keine Frist fest und löscht keine Einträge. Server-, Proxy- und Dienstprotokolle sowie Fehler nach Beginn der Antwort sind separat im isolierten Betrieb zu prüfen.

**P0.3c – [Datenschutzmatrix](DATENSCHUTZMATRIX.md).** Datenklassen und Zugriffswege sind erfasst. Vor Freigabe je Zweck die Betreiberentscheidungen dokumentieren und die Fälle T1 bis T4 mit synthetischen Daten abnehmen.

**P0.3d – Lokale E-Mail-Übersicht.** Die Abfrage liefert nur Betreff, Absender, Empfangszeit und Lesestatus. Der Test am Hauptfenster prüft Suche, Zähler und den unveränderten synthetischen Nachrichtentext in SQLite. Die Aufbewahrung vorhandener Inhalte bleibt offen.

**P0.3e – Lokale Ticketübersicht.** Die Übersicht lädt Nummer, Titel und Status. Der Test mit einem verknüpften Ticket prüft Suche, Zähler und die unveränderten Verweise in SQLite. Ticketinhalte und Aufbewahrung bleiben separat zu bewerten.

**P0.3f – Teilnachweis T2.** Im lokalen Planer wurden Titelkorrektur, Erledigen, Abbruch und Bestätigung der Löschung mit zwei fiktiven Personen geprüft. Ein neuer Prozess las nach Abbruch und nach Löschung jeweils die erwarteten Datensätze. Die [Datenschutzmatrix](DATENSCHUTZMATRIX.md) beschreibt die verbleibenden Prüfungen.

**Planer – Eingabefehler.** `test_planner_preserves_long_title` prüft für Aufgaben und Termine, dass ein Titel mit 101 Zeichen zur Korrektur offen bleibt. Nach der Korrektur auf 100 Zeichen entsteht auch bei zweimaligem Betätigen von Speichern nur ein Eintrag.




Vor P1 für jede Datenklasse Zweck, Rechtsgrundlage, Empfänger, Speicherort, Frist, Auskunft, Berichtigung und Löschung dokumentieren. Zuständigkeit für Vorfälle und Prüfung einer Datenschutz-Folgenabschätzung festlegen. Protokolle auf erforderliche Ereignisse begrenzen, Zugriffe darauf regeln und Fristen automatisiert testen. Lokale Dateirechte und Geräteschutz auch für temporäre Exporte prüfen.

**Abnahme** mit zwei getrennten Teams, Mehrfachrollen, einem gesperrten Konto und entzogener Mitgliedschaft. Server prüft jede Aktion und jedes Objekt anhand eigener Zuordnungen. Fehlende Zuordnung verweigert Zugriff auch auf Suche, Zähler, Exporte, Dateien und spätere Echtzeitereignisse. Ein synthetischer Auskunfts- und Löschfall umfasst alle Speicherorte und die Wiederherstellung aus P0.2.

### P0.4 Installation und Betrieb reproduzierbar prüfen

**P0.4a teilweise geprüft.** Der [Starttest](INSTALLATION.md#entwicklungsprüfung-p04a) prüft den Worktree aus einem fremden Ordner mit isoliertem Profil, einschließlich Modulpfad, Anwendungsversion, Symbol und erneutem Laden der Testdaten. Die vorhandene editierbare Umgebung verweist ohne gesetzten Quellpfad auf den ursprünglichen Checkout.

**P0.4b – Transportschutz im Client.** Die [Clienttests](../tests/test_remote.py) prüfen die Adressauswahl und den Verbindungsdialog. HTTP bleibt auf `localhost`, `127.0.0.1` und `::1` beschränkt. Im Test ließ sich eine externe HTTP-Adresse weder testen noch übernehmen. Bei simulierten Zertifikats- und Verbindungsfehlern zeigte der Dialog einen neutralen Hinweis. Scheiterte die Einrichtung des Prüfkontexts, erreichte keine Anfrage den Testtransport.

Der Client übergibt HTTPX die aktivierte Zertifikatsprüfung oder bei gesetztem `DESKFLOW_CA_FILE` einen Prüfkontext. Der Test ersetzt die Kontextfabrik und kontrolliert die Übergabe einschließlich Hostnamenprüfung. Bei HTTP 301, 302, 303, 307 und 308 ging eine Anfrage mit synthetischem Kennwort, Sitzung und Backend-Freigabe nur an die ursprüngliche Adresse. Die Transportattrappe führt keinen TLS-Handshake aus. Vertrauenskette, abgelaufene Zertifikate, falsche Hostnamen, Zertifikatswechsel und PostgreSQL müssen im getrennten Labor geprüft werden.

Im getrennten Labor die automatische Zertifikatserneuerung einrichten und die Serverhärtung prüfen. Den persönlichen Desktopablauf mit dem Windows-Anmeldespeicher am Laborserver abschließen.

**P0.4c – [Wheel lokal geprüft](TESTING.md#wheel-lokal-prüfen).** Im Linux-Test stimmten die 40 Paketdateien mit dem Quellstand überein. Desktop und Serverfabrik ließen sich aus der getrennten Installation laden. Die Windows-Installation und der Abgleich des tatsächlich eingesetzten Serverimages bleiben offen.

**P0.4 – [Erneute Paketprüfung für 251311a](TESTING.md#p04--paketabnahme-des-kandidaten-251311a).** Linux-Wheel, installierte Filter nach Neustart und Serverstatus im TestClient geprüft. Der separate TLS-Versuch auf Loopback bestätigte zwei erfolgreiche und drei abgelehnte Verbindungen. Die Betriebsabnahme mit Windows, PostgreSQL und echter Zielinfrastruktur sowie die Wiederherstellung bleiben offen.

**P0.4d – Lokales Übertragungspaket.** `tests/test_package.py` prüft anhand synthetischer Quellen Auswahl, Archivinhalt, SHA-256 und Fehler vor dem Austausch. Die [Übertragung](DEPLOYMENT.md) und der Austausch unter Windows bleiben separat zu prüfen.

Nach P0.1 bis P0.3 auf frischem Windows-Testsystem gemäß [Installation](INSTALLATION.md) Desktopstart, Update, Rückkehr zur vorherigen Version und erneuten Start mit erhaltenen Testdaten prüfen. Abhängigkeiten und Paketstand nachvollziehbar festhalten. Im getrennten Labor PostgreSQL-Migrationen, gleichzeitige Änderungen, TLS-Erneuerung, Firewall, minimale Dienstrechte und Neustart prüfen. Die installierte Version mit dem freigegebenen Paket vergleichen, da laut Fehlerliste bereits ein alter Paketstand trotz erfolgreicher Statusantwort ausgeliefert wurde.

**Abnahme** mit dokumentiertem Neuaufbau, abgelehntem ungültigem Zertifikat, geprüftem Rückweg und unabhängiger Sicherheitsprüfung. Kritische Befunde vor Freigabe schließen. Testtransport wegen der Starlette-Warnung separat auf Kompatibilität prüfen.

## P1 für gemeinsame Arbeit

Die Reihenfolge folgt den fachlichen Abhängigkeiten. Entwicklung und Abnahme bis zur Freigabe ausschließlich mit fiktiven Daten.

| Paket | Voraussetzung und Änderung | Abnahmekriterium |
| --- | --- | --- |
| P1.1 Personal und Teams | Nach P0.3 Konten mit getrennten Mitarbeiterprofilen, Teamleitung und befristeter Vertretung verbinden. Geburtstag nur freiwillig freigeben. | Widerruf entfernt Anzeigen auch aus der Übersicht. Eine abgelaufene Vertretung verliert Zugriff ohne Neuanmeldung. |
| P1.2 Projekte und Dateien | Nach P1.1 Mitgliedschaften, Meilensteine, Leserechte, Bearbeitung, Verwaltung und Dateiversionen ergänzen. P0.2 erweitern. | Austritt sperrt auch alte Downloadverweise. Wiederherstellung erhält Versionen und Rechte. |
| P1.3 Aufgaben und Kalender | Nach P1.1 zunächst gemeinsame Aufgaben und Teamtermine serverseitig anbieten, nach P1.2 Projekte zuordnen. Private Termine, Serien, Zeitzonen und Erinnerungen berücksichtigen. | Fremde sehen keine privaten Details. Sommerzeitwechsel und Serienausnahme stimmen. Gleichzeitige Bearbeitung meldet einen Konflikt ohne stillen Datenverlust. |
| P1.4 Optionaler Abgleich | Nach P1.3 Entscheidung über Datenhoheit und Architektur einholen. Freiwilligen Import mit Vorschau vom laufenden Abgleich trennen. Stabile Kennungen, Versionsstände und Löschmarkierungen vorsehen. | Ohne Auswahl bleibt alles lokal. Abbruch und Wiederholung erzeugen keine Duplikate. Konflikte sind auflösbar, gelöschte Objekte kehren nach Offlinebetrieb nicht zurück. |
| P1.5 Arbeitszeit | Nach P1.1 und Datenschutzprüfung Pausen, Korrekturen mit Begründung und Freigabe sowie Monatsausgabe ergänzen. | Nur zuständige Rollen sehen Zeiten. Messengerstatus und Arbeitszeit bleiben unabhängig. Keine Aktivitäts- oder Standortüberwachung. |

## P2 für Kommunikation und mobile Aufträge

1. **Helpdesk und E-Mail** nach P1.2 und P1.3. Kunden, Kontakte, Ticketnummern, Verlauf und interne Notizen zuerst bereitstellen. Danach Gmail über OAuth mit minimalen Berechtigungen und sicherer Tokenablage anbinden. Externe Bilder sperren, HTML bereinigen, Anhänge niemals automatisch öffnen. Abnahme mit Attrappen für Entwurf, Antwort, Weiterleitung, Suchtreffer, Ticketumwandlung und widerrufene Zustimmung. Kein Versand ohne ausdrückliche Bestätigung und kein Doppelversand nach Zeitüberschreitung.
2. **Messenger** nach P1.1 und P1.2. Einzel-, Team- und Projektchats mit Lesestand und freiwilligem Anwesenheitsstatus einführen. Vor jeder WebSocket-Zustellung und jedem Anhangzugriff Mitgliedschaft prüfen. Abnahme durch Rechteentzug bei offener Verbindung und anschließende Wiederverbindung ohne fremde Historie.
3. **Google Calendar und Tasks** erst nach P1.4 je Dienst getrennt aktivieren. Attrappen für abgelaufene Zustimmung, Kontowechsel, doppelte Zustellung und gelöschte Serientermine müssen die Trennung bestätigen.
4. **Android-Begleiter** nach P0 und eigener Architekturfreigabe. Der PC verwaltet Auftrag und Zustand. Ein gekoppeltes Testgerät darf zunächst ausschließlich einen inhaltsfreien Testauftrag bestätigen (ACK). Bindung an Gerät und Auftrag, authentifizierten Kanal, eindeutige Kennung, Ablaufzeit und Widerruf vorsehen. Keine Shell, beliebigen URLs, Dateizugriffe, Bedienung anderer Apps oder Hintergrundüberwachung. Im isolierten Versuch zählt genau eine gültige Bestätigung. Wiederholte, verspätete, fremde oder nach Entkopplung eingehende Antworten ändern keinen Zustand. Bei Offlinebetrieb zeigt der PC den Ablauf an. Jede weitere Aktion braucht eine eigene Rechte- und Datenschutzprüfung.

## Nachweismatrix

Die Zuordnung dient der Planung. Sie belegt weder Rechtskonformität noch eine Zertifizierung. Verantwortliche prüfen die Anwendbarkeit und den aktuellen Stand vor der Freigabe anhand der [DSGVO](https://eur-lex.europa.eu/eli/reg/2016/679/oj/deu) und des [BSI IT-Grundschutz-Kompendiums, Referenzausgabe 2023](https://www.bsi.bund.de/SharedDocs/Downloads/DE/BSI/Grundschutz/IT-GS-Kompendium/IT_Grundschutz_Kompendium_Edition2023.pdf?__blob=publicationFile&v=4).

| Bezug | Orientierung | Verantwortlich und vorzulegender Nachweis | Stand |
| --- | --- | --- | --- |
| P0.1 und P1 | Art. 25, 32 DSGVO und ORP.4 | Entwicklung dokumentiert Rollenmatrix, Ablehnungen und Sitzungsentzug je Version. | DF-004 bis DF-006 mit Attrappen geprüft, Betriebsnachweis offen |
| P0.2 | Art. 32 DSGVO und CON.1, CON.3 | Betrieb legt Inventar, Schlüsselverfahren und gemessenen Wiederanlauf einschließlich Negativtests vor. | Komplettnachweis fehlt |
| P0.3a | Art. 25 und 32 DSGVO sowie ORP.4 | Entwicklung prüft mit `assert_admin_denied` je Verwaltungsoperation Status, Antwortkörper und unveränderte Tabellen. | Lokal mit SQLite geprüft, Betriebsnachweis offen. Keine Konformitätsaussage. |
| P0.3b | Art. 5 Abs. 1 lit. c und e, Art. 25 und 32 DSGVO sowie OPS.1.1.5 | Entwicklung prüft synthetische Marker in Audit, Fehlerantwort und Python-Protokoll. Betrieb dokumentiert Berechtigungen, Fristen und Löschtest. | FastAPI-Testclient mit SQLite geprüft. Betriebsnachweise offen, keine Konformitätsaussage. |
| P0.3c | Art. 5, 25, 30 und 32 DSGVO sowie CON.2, ORP.4, OPS.1.1.5 und CON.3 | Fachverantwortliche und Betrieb prüfen Datenklassen, Auskunft, Korrektur, Löschung und Wiederanlauf. | Matrix erstellt, Entscheidungen und Gesamtprüfungen T1 bis T4 offen. |
| P0.3d | Art. 5 und 25 DSGVO | [Desktoptests](../tests/test_deskflow.py) prüfen mit `test_overview_columns` die Spaltenzugriffe und mit `test_overview_reads_local_metrics` den GUI-Snapshot. | Lokal mit SQLite und Qt offscreen geprüft. |
| P0.3e | Art. 5 und 25 DSGVO | `test_overview_columns` prüft die Ticketspalten, `test_overview_reads_local_metrics` den Datenstand des Hauptfensters und die gespeicherten Verweise. | Mit synthetischen Daten und Qt offscreen geprüft. |
| P0.3f | Art. 5, 16 und 17 DSGVO | `test_planner_privacy` vergleicht Aufgaben und Termine vor und nach zwei Neustarts. | Teilnachweis mit temporärem SQLite und Qt offscreen. Rücksicherung offen. |
| P0.3 | Art. 5, 6, 12 bis 22, 30, 35 DSGVO und CON.2 | Fachverantwortliche und Datenschutz prüfen Verarbeitungsverzeichnis, Fristen, Betroffenenanfragen und Risikobewertung. | Offen |
| P0.4b | Art. 32 DSGVO | `test_transport_options`, `test_redirect` und `test_transport_dialog` prüfen Clientoptionen, Weiterleitungen und Fehleranzeigen. | Synthetischer Teilnachweis. TLS und PostgreSQL im Betrieb offen. |
| P0.4c | OPS.1.1.3 | Paketinhalt und installierte Dateien gegen den vorgesehenen Commit prüfen. | Wheel unter Linux geprüft. Container und Windows offen. |
| P0.4 | Art. 32 bis 34 DSGVO und OPS.1.1.3, OPS.1.1.5 | Betrieb und Qualitätssicherung protokollieren Aktualisierung, Protokollschutz und Vorfallübung mit Eskalationswegen. | Laborhinweise vorhanden, erneute Abnahme offen |
| P2 | Art. 25, 32 DSGVO und ORP.4 | Entwicklung weist je Integration Einwilligungs- beziehungsweise Berechtigungsstatus, Entkopplung und Datenminimierung nach. | Geplant |

## Ursprüngliches Prüfprotokoll und Dokumentationspflege

- 94 versionierte Dateien inventarisiert. Alle 46 versionierten Python-Dateien strukturell analysiert. Funktionspfade und ausgewählte Fehlerfälle vertieft geprüft. Eine manuelle Zeilenprüfung sämtlicher Dateien und eine Messung der Zweigabdeckung stehen aus.
- Im separaten Worktree mit vorhandener Entwicklungsumgebung liefen 63 Pytest-Fälle erfolgreich in 28,68 Sekunden. Eine Starlette-Warnung betrifft HTTPX. Qt lief ohne sichtbares Fenster. `tests/test_deskflow.py` prüft den Modulstart, Neustart und Betriebsartwechsel. `tests/test_database.py`, `tests/test_remote.py` und `tests/test_server.py` verwenden temporäre Datenbanken oder Attrappen. Dieser ursprüngliche Prüflauf ging den Regressionstests für DF-004 bis DF-006 voraus. Ruff meldete beim lokalen Prüflauf keine Beanstandung.
- Keine Neuinstallation, keine visuelle Abnahme, kein echter Windows-Anmeldespeicher, keine PostgreSQL-Instanz, kein Deployment und keine Wiederherstellung ausgeführt. Vorhandene Laborberichte bleiben getrennt von den aktuellen Ergebnissen.
- Der Vergleich der Git-Objektkennungen ergab keine identischen versionierten Dateien. Die beiden Compose-Dateien erfüllen unterschiedliche Aufgaben. Für Logoformate und Bildschirmfotos ist keine Löschfreigabe ableitbar. Keine Datei ist bisher eindeutig entbehrlich.
- Die [README](../README.md) beschreibt den Entwicklungsstand. Der [Projektplan](project_plan.md) bündelt die Fachanforderungen ohne parallelen Versionsfahrplan. [Architektur](ARCHITECTURE.md) und [Sicherheitskonzept](SECURITY.md) verweisen auf Anforderungen beziehungsweise Betriebsprüfungen.
- Die Befunde zu P0.1 stehen in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md), Ursachen und Prüfverfahren in [LEARNINGJOURNEY.md](../LEARNINGJOURNEY.md). Der [CHANGELOG](../CHANGELOG.md) führt die Änderungen bis zur Freigabe als unveröffentlicht.
