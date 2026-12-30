# DeskFlow v0.4.0 – regulärer Portfolio-Release

**Nur für isolierte Tests mit fiktiven Daten. Keine Produktivfreigabe.** Grundlage ist der unveränderte Anwendungscode von [Main am 30.12.2026](https://github.com/svenschult/deskflow/commit/8f1668b953580edb9dc0841d97d171b4f9486d75). Gegenüber dem Entwicklungspaket ändern sich nur die Paketversion auf `0.4.0` und die Dokumentation.

## Prüfstand

Unter Linux bestanden mit dem getrennt installierten Wheel `0.4.0` alle 316 synthetischen Tests einschließlich age 1.4.0. Eine bekannte Starlette-Warnung zum TestClient blieb bestehen. Alle 44 Paketdateien stimmten mit den Quellen überein. Der Desktop startete und schloss mit Qt offscreen in einem isolierten Testprofil.

### Windows-Prüfung der Vorversion

Am 30.12.2026 hat Sven den Stand `8f1668b953580edb9dc0841d97d171b4f9486d75` als **0.4.0.dev1** in einem separaten Windows-Checkout frisch installiert. `pip check` meldete keine Probleme. In der sichtbaren Desktop-Oberfläche legte er eine Testaufgabe ohne Fälligkeit an. Nach regulärem Schließen und Neustart waren dieselbe offene Aufgabe und die angeheftete Navigation weiterhin sichtbar. Der Versuch verwendete ausschließlich isolierte SQLite- und INI-Daten. Er deckt weder ein normales Benutzerprofil noch Serverbetrieb oder Wiederherstellung ab. Das Paket **0.4.0** wurde damit nicht unter Windows geprüft.

Im früheren Entwicklungsstand bestanden unter Linux 316 von 316 synthetischen Tests mit age. Auf dem [Windows-Standardrunner](https://github.com/svenschult/deskflow/actions/runs/52255559762/job/161596703754) bestanden 273 von 273 ausgeführten Tests. Für 43 weitere Fälle fehlte eine geprüfte Windows-Version von age. Das damalige Wheel 0.3.0 bestand den Vergleich aller 44 Paketdateien, die Prüfung des Desktop-Einstiegs und den Test des nativen Anmeldespeichers einschließlich Bereinigung. Diese Ergebnisse gelten für die jeweils geprüften Versionen.

Offen bleiben die unabhängige aktuelle Identitäts- und Rechtequelle, eine dauerhafte Zugriffssperre beim Import und die Betreiberfreigabe. Der Prüfplan öffnet kein Ziel. Auch Windows mit age, die sichtbare Bedienprüfung des Pakets 0.4.0, vollständige Wiederherstellung mit sicherem Wiederanlauf und TLS im Zielbetrieb stehen aus.

## Vergleichsstände

- **Historische Basis der ersten Paketprüfung:** [`feat/terminfilter` bei `251311a011052783dd3a33889a479550d44a3de2`](https://github.com/svenschult/deskflow/commit/251311a011052783dd3a33889a479550d44a3de2). Der GitHub-Zweig zeigte beim Abgleich auf diesen Commit. Für Wiederholungen die feste Kennung verwenden.
- **Vorheriger regulärer Release:** [v0.2.0](https://github.com/svenschult/deskflow/releases/tag/v0.2.0) bei `e96e73e`. Bereits die danach veröffentlichte [Vorabversion v0.3.0](https://github.com/svenschult/deskflow/releases/tag/v0.3.0) brachte die getrennte Serveranmeldung, Rollenverwaltung, das geschützte Backend, das Glasdesign und die korrigierte Rückkehr zum Arbeitsbereich.
- **Ursprüngliches Audit:** Der Tag `v0.3.0` verweist auf denselben Quellstand wie die [ursprüngliche Prüfung](ENTWICKLUNGSROADMAP.md) mit 63 Tests, Commit `7b38912175bf783d3daea79e00afd81f0fe4c5ac`. Die erste Paketprüfung folgt 23 Commits später. Die historischen Laborberichte gelten für den jeweils damaligen Stand.

## Änderungen seit v0.3.0

- Lokale Aufgaben lassen sich nach Status und Fälligkeit filtern, Termine nach Kalendertag. Die Auswahl folgt der sichtbaren ID. Zu lange Titel bleiben zur Korrektur erhalten. Mail- und Ticketübersichten laden weniger Daten.
- Speicherfehler und Sitzungsverlust sperren geschützte Ansichten. Unklare Schreibausgänge bleiben sichtbar. Beim freiwilligen Verlassen oder Rollenwechsel schützt eine Rückfrage geänderte Einstellungen beziehungsweise Rechte. Sicherheitsereignisse sperren sofort. Einzelheiten stehen unter [DF-004 bis DF-009](../KNOWN_ISSUES.md).
- Die API begrenzt Fehlerdetails vor Antwortbeginn. Das Übertragungspaket ersetzt sein Ziel erst nach Inhaltsprüfung. Der [Sicherungsprototyp](SICHERUNGSKONZEPT.md) vergleicht synthetische Inventare und Nutzdaten im Speicher. Verschlüsselte Komplettsicherung und Wiederherstellung fehlen weiterhin.

## Installation und Prüfstand

Für einen künftigen Quelltest in einem leeren Windows-Testprofil den Kandidaten separat auschecken. Im Projektordner mit PowerShell und Python 3.13 ausführen. Nur auf dem Testsystem freigegebene Paketquellen verwenden.

```powershell
git rev-parse HEAD
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m deskflow
```

Vor der Installation bei abweichendem Commit abbrechen. Der Einzelplatz benötigt keinen Server. Für die vollständige Testsuite in einer eigenen Testumgebung die Gruppen `.[server,dev]` mitinstallieren. [Installation](INSTALLATION.md) und [Testanleitung](TESTING.md) erläutern Modulpfad, Migrationen und Testprofil.

**Historischer Prüfstand 251311a:** 246 synthetische Tests bestanden im Linux-Cloud-Lauf und bei der unabhängigen Wiederholung. Qt lief ohne sichtbares Fenster, SQLite temporär, die Server- und Transporttests isoliert. Ruff und die Formatprüfung bestanden. Starlette warnt vor der auslaufenden HTTPX-Integration des TestClient. Vor einem Wechsel die Kompatibilität separat prüfen. Der erste Lauf ohne installierte Projektmetadaten und die Korrektur sind in der [LearningJourney](../LEARNINGJOURNEY.md) dokumentiert. Die [erneute Paketprüfung](TESTING.md#p04--paketabnahme-des-kandidaten-251311a) bestätigte die 246 Tests in der Wheel-Umgebung und prüfte den installierten Desktop gesondert.

## Abnahme nach der Roadmap

| Bereich | Stand und Beleg | Noch erforderliche Prüfung im getrennten Labor |
| --- | --- | --- |
| P0.1 Sitzungen | **Teilweise.** [Clienttests](../tests/test_remote.py) prüfen Speicherfehler, Zeitüberschreitung, verspätete Antworten und Entwurfsverlust mit Attrappen. | Im echten Windows-Anmeldespeicher mit Testkonto Schreiben, Lesen, Löschen und Neustart nach Störung prüfen. Beide Fenster müssen sperren. Alte Rechte dürfen nicht zurückkehren. Bestätigten Widerruf serverseitig nachweisen, offenen Widerruf und Bereinigungsreste sichtbar melden. Protokolle auf Testmarker prüfen. |
| P0.2 Komplettsicherung | **Offen.** Die [Inventartests](../tests/test_backup_inventory.py) prüfen Namen, Größen und SHA-256. Der [age-Teilversuch](SICHERUNGSKONZEPT.md#p02--isolierter-empfängertest-mit-age-140) belegt mit einem [synthetischen Arbeitsplatzprofil](../src/deskflow/workplace_backup.py) die Prüfung eines verschlüsselten Manifests gegen einen separat vorgegebenen Sollwert und die Übernahme in ein leeres Speicherziel. Der [PostgreSQL-Rundlauf](TESTING.md#postgresql-rücksicherung-im-isolierten-labor) bestätigt die getrennte Rücksicherung mit Neustart und ungültigen alten Sitzungen im Labor. Die [Quarantäne](SICHERUNGSKONZEPT.md#quarantäne-alter-serverrechte-im-testmodell) sperrt alte Rechte im SQLite-Testmodell. Die [Sperrprüfung am PostgreSQL-Testziel](TESTING.md#postgresql-quarantäne-am-getrennten-testziel) bestand auch nach Neustart. Betrieblicher Zielschutz, unabhängiger aktueller Sollstand und gemeinsamer Wiederanlauf bleiben Freigabehindernisse. | Werkzeug, Schlüsselverwaltung, Aufbewahrung und Zeitziele freigeben. Alle verwalteten Testdaten verschlüsselt sichern, Manifest unabhängig authentifizieren und auf leerem zweiten Ziel wiederherstellen. Nach Neustart Mengen, Beziehungen, Rollen, Aufgaben, Termine und Prüfsummen vergleichen. Sitzungen und Backend-Freigaben bleiben ungültig. Falscher Schlüssel, Manipulation, fehlende Datei, Pfadübergriff und Platzmangel müssen ohne Überschreiben abbrechen. Klartextreste, Dauer und Datenverlust prüfen. Keine automatische Cloud-Übertragung. |
| P0.3 Datenschutz und Rechte | **Teilweise.** [API-Tests](../tests/test_server.py) und [Planertests](../tests/test_deskflow.py) belegen Verwaltungsrechte, Fehlerausgaben und lokale Korrektur und Löschung. | Mit zwei Teams, Mehrfachrollen, Kontosperre und Mitgliedschaftsentzug alle verfügbaren Zugriffe prüfen. Künftige Fachobjekte einschließlich Suche, Export und Zähler vor Aktivierung getrennt abnehmen. Nach [Datenschutzmatrix](DATENSCHUTZMATRIX.md) Auskunft, Berichtigung und Löschung über alle Speicherorte einschließlich Rücksicherung prüfen. Betreiber legt Rechtsgrundlagen, Fristen und Protokollzugriffe fest. |
| P0.4 Installation und Betrieb | **Teilweise.** Linux-Start aus dem Wheel, Filter nach Neustart, TLS mit künstlichen Zertifikaten auf Loopback und [Archivtests](../tests/test_package.py) sind belegt. Das [PostgreSQL-Labor](TESTING.md#postgresql-18-im-isolierten-linux-labor-am-28122026) bestätigt die Migration mit Referenzdaten, den Transaktionsabbruch und den API-Rechteentzug. | Sauberes Windows-System mit nativem Profil, GUI-Starter, Filtern, Neustart und Update prüfen. Der [Paralleltest und Schemarückweg](TESTING.md#konkurrierender-rechteentzug-und-schemarückweg) deckt eine Sperrreihenfolge und die getrennte Rückkehr auf 0001 ab. Betriebsrollen, konkurrierende Änderungen unter Last und vollständigen Versionswechsel im Zielsystem prüfen. TLS im Zielsystem, Zertifikatswechsel und Ablehnung fremder, abgelaufener oder zum Host unpassender Zertifikate nachweisen. Rückweg üben und unabhängige Sicherheitsprüfung abschließen. Kritische Befunde vor Freigabe beheben. |

## Paketidentität und Rückweg

1. **Version prüfen.** Der Desktop liest die installierten Metadaten. Für diesen Kandidaten muss die Version aus [pyproject.toml](../pyproject.toml) mit `0.4.0` im installierten Wheel übereinstimmen.
2. **Paket eindeutig zuordnen.** Der Linux-Vergleich aller 40 Paketdateien wurde nach `5eedf78` für `251311a` wiederholt. Beide Builds melden 0.3.0. Für den freigegebenen Paketstand aus sauberem Quellbaum neu bauen. Commit, Werkzeugstände, aufgelöste Abhängigkeiten und SHA-256 festhalten. Module, Bilder, Symbol und Einstiegspunkte mit dem Quellstand vergleichen. Das Wheel in einer frischen Umgebung außerhalb des Quellbaums starten. Beim [Serverpaket](DEPLOYMENT.md) Archiv, Abbild und laufende Version getrennt vergleichen. Eine erfolgreiche Statusantwort verdeckte früher einen veralteten Container.
3. **Rückweg vor dem Update erproben.** Vorversion samt Abhängigkeiten, Konfiguration und passendem Schema getrennt aufbewahren. Ohne geprüfte Wiederherstellung keine bestehenden Daten übernehmen. Bei Abweichungen Schreibzugriffe stoppen, fehlerhaften Stand isolieren und die Vorversion mit dem zugehörigen Testbestand auf leerem Ziel starten. Keine ältere Anwendung auf ein neueres Schema ansetzen. Datenvergleich, Neuanmeldung und gesperrte Altsitzungen protokollieren. Bei ungeklärtem Datenverlust bleibt die Freigabe gesperrt.

Für jede offene Prüfung Commit, Paketprüfsumme, Umgebung, Prüfer, Ergebnis und Restbefunde festhalten. Die [Roadmap](ENTWICKLUNGSROADMAP.md) bleibt maßgeblich. DSGVO und BSI IT-Grundschutz dienen als Orientierung. Eine Rechtskonformität oder Zertifizierung wird damit nicht bestätigt.

### Laborabnahme für den Wiederanlauf bleibt offen

Die vollständige Wiederanlaufprüfung erfordert eine gesonderte Freigabe. Der [Rundlauf im Arbeitsspeicher](SICHERUNGSKONZEPT.md#rundlauf-mit-getrenntem-testziel) und die [isolierten PostgreSQL-Versuche](TESTING.md) belegen einzelne Schritte mit fiktiven Daten.

- [ ] Isoliertes Windows- und PostgreSQL-Labor mit zwei fiktiven Profilen, getrennten Rollen, Testzertifikaten und Testschlüsseln vorbereiten. Keine Produktionszugänge oder echte Daten verwenden.
- [ ] Neuinstallation, Anmeldespeicher, Rechteentzug und TLS prüfen. Falscher Hostname, unbekannte Zertifikatskette und fehlende Freigabe müssen den Zugriff verhindern.
- [ ] Vor dem Update den Ausgangsstand und die Sollmengen festhalten. Migration am Testbestand prüfen und einen Abbruch simulieren. Rollback mit passender Vorversion von Anwendung und Daten nachweisen.
- [ ] In einer zweiten, leeren Umgebung getrennt wiederherstellen. Falschen Schlüssel, Manipulation und Platzmangel ohne Teilübernahme prüfen. Nach Neustart Beziehungen, Aufgaben, Einstellungen und Rechte vergleichen. Alte Sitzungen und Freigaben müssen ungültig bleiben.
- [ ] Versionen, Prüfsummen, Dauer, Datenverlust und Abweichungen ohne Geheimnisse protokollieren. Freigabe erst nach Bewertung der offenen Befunde.

### Windows-Abnahme der Zugriffssperre bleibt offen

Der [Controller-Test](SICHERUNGSKONZEPT.md#zugriffssperre-außerhalb-des-importziels) lief unter Linux. Eine neue Instanz startet gesperrt. Ein nativer Windows-Neustart wurde nicht geprüft. Für eine spätere Abnahme kommt ein separat freigegebenes, isoliertes Windows-Testsystem mit fiktiven Profilen und einem getrennten Datenbankziel infrage. Vor dem Import und nach erzwungenem Prozessabbruch, Rollback und Rechnerneustart prüfen, dass weder ein zweiter Serverprozess noch ein normaler Anwendungszugang das Ziel erreichen. Erst nach unabhängigem Rechteabgleich darf eine gesonderte Betreiberfreigabe vorgesehen werden. Der Windows-Runner ersetzt diese Prüfung nicht.
