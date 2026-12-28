# DeskFlow: Lern- und Entwicklungsdokumentation

## Ziel dieses Dokuments

Die technischen Entscheidungen hinter den Entwicklungsständen festhalten.

# Version 0.1.0: Oberfläche

## Gelernt

Eine gemeinsame Quelle für Farben und Abstände erleichtert den Wechsel zwischen hellem und dunklem Modus.

## Technische Inhalte

PySide6, SVG-Liniensymbole, zentrale Übergänge und QSettings.

## Erkenntnisse

Auch laufende Animationen müssen beim Abschalten ihren Endzustand erreichen.

# Version 0.2.0: Lokale Daten

## Gelernt

Dauerhafte Daten erfordern Tests über das Schließen einer Verbindung und den Neustart der Anwendung hinweg.

## Technische Inhalte

SQLite-Transaktionen, versionierte Migrationen, Qt-Threadpool und Signale.

## Erkenntnisse

Eine fehlgeschlagene Migration muss den vorherigen Zustand erhalten. Fiktive Einträge brauchen eine von lokalen Daten getrennte Lebensdauer.

# Version 0.2.0: Navigation

## Erkenntnisse

Mit 16 Zielen reicht die minimale Fensterhöhe für eine starre Liste nicht aus. Ein eigener Scrollbereich hält die Einstellungen erreichbar und bringt über die Suche gewählte Ziele ins Blickfeld.

# Version 0.2.0: Automatisierte Screenshots unter Windows

## Bestätigter Ablauf und Ursache

Das Aufnahmeskript legte eine temporäre SQLite-Datenbank an und aktivierte den Demonstrationsmodus. Beim Öffnen startete das Hauptfenster zusätzlich seine eigene asynchrone Datenbankinitialisierung über einen `DatabaseJob` im Qt-Threadpool. Erst wenn das Fenster das Ergebnis verarbeitet hat, steht der geladene Datenstand in `snapshot` bereit.

Der erste Versuch wartete nach dem Anzeigen des Fensters pauschal 900 Millisekunden. Danach war `snapshot` noch `None`. Der Zugriff auf `snapshot.demo` löste einen `AttributeError` aus. Damit scheiterte die Vorbereitung der Aufnahme bereits vor dem ersten Aufruf von `grab()`. Die feste Wartezeit garantierte keinen abgeschlossenen Anwendungsstart.

Beim anschließenden Aufräumen verweigerte Windows das Löschen von `demo.sqlite3` wegen einer Dateisperre (`WinError 32`). Die Datei blieb bis zur späteren Bereinigung lokal zurück. Siehe [DF-002](KNOWN_ISSUES.md#df-002).

## Was ungeklärt blieb

Aus dem fehlenden Datenstand allein lässt sich nicht ableiten, ob der Datenbankauftrag noch lief oder Qt das Ergebnis noch nicht verarbeitet hatte. Eine noch offene SQLite-Verbindung könnte die Dateisperre erklären. Welcher Prozess die Datei tatsächlich offen hielt, wurde nicht ermittelt.

## Umgesetzte Korrektur im Aufnahmeablauf

1. Das Skript verarbeitete Qt-Ereignisse und prüfte in kurzen Abständen, ob ein Datenstand vorlag und `database_busy` beendet war. Die Prüfschleife war auf 1.200 Durchläufe mit je 10 Millisekunden Wartezeit begrenzt.
2. Es wartete mit `QThreadPool.globalInstance().waitForDone()` auf die Hintergrundaufträge, verarbeitete erneut Qt-Ereignisse und prüfte vor der Aufnahme ausdrücklich, dass der Datenstand vorhanden und der Demonstrationsmodus aktiv war.
3. Für lesbare Windows-Schriften verwendete es nach einem Entwurf mit fehlenden Schriftzeichen das native Windows-Backend mit ausgeblendetem Fenster. Beide Farbschemata wurden mit fiktiven Daten aufgenommen und visuell geprüft.
4. Nach den Aufnahmen schloss das Skript das Fenster und wartete vor dem Verlassen des temporären Verzeichnisses erneut auf den Threadpool. Die neuen Durchläufe endeten ohne gemeldeten Bereinigungsfehler.

Die Korrektur betraf den einmaligen Aufnahmeablauf für die Veröffentlichung. Der Anwendungscode blieb dabei unverändert.

## Erkenntnisse und Vorbeugung

- Für künftige Aufnahmen ein eindeutiges Erfolgssignal oder einen geprüften Bereitschaftszustand verwenden. Auch nach Ende eines Hintergrundauftrags muss die Oberfläche dessen Ergebnis verarbeitet haben.
- Eine Frist für den gesamten Start vorsehen. Bei Zeitüberschreitung oder Datenbankfehler die Aufnahme mit einer verständlichen Meldung abbrechen. Die bisherige Schleifengrenze begrenzte das anschließende `waitForDone()` nicht.
- Auch bei Ausnahmen das Fenster in einem `finally`-Block schließen und laufende Datenbankzugriffe vor der Bereinigung beenden. Nur das eindeutig zugeordnete temporäre Testverzeichnis bereinigen.
- Verzögerten Start und Abbruch unter Windows mit fiktiven Daten testen. Dabei prüfen, dass keine Aufnahme vor der Freigabe entsteht und sich die temporären Dateien anschließend entfernen lassen.

# Version 0.3.0

## Navigation und Farbschema

Bei DF-001 wurde die Farbe unter den Schaltflächen bei gleicher Fenstergröße verglichen. Ohne Regel für das Inhaltswidget lieferte das Bild im dunklen Modus `#efefef`. Eine Änderung nur am sichtbaren Ausschnitt des Scrollbereichs ergab denselben Wert. Qt hatte für den Inhalt die automatische Hintergrundfüllung aktiviert. Erst die direkte Zuweisung der zentralen Oberflächenfarbe an das Inhaltswidget ergab `#151C2A`. Der Regressionstest prüft zusätzlich helle Darstellung, kompakte Navigation und eine Höhe mit Scrollleiste.

## Ressourcen nach einem Aufnahmefehler

Bei DF-002 ließ sich die Demo-Datei während der späteren Untersuchung exklusiv öffnen. Das sagt nichts über den früheren Sperrinhaber aus. Die Inhaltsprüfung erfolgte schreibgeschützt. Das Aufnahmewerkzeug verwendet ein eigenes temporäres Verzeichnis, prüft den geladenen Demozustand, schließt das Fenster auch bei Fehlern und wartet auf den Threadpool. Ein Test prüft die anschließende Entfernung des gesamten Testverzeichnisses.

## Betriebsarten und Tests

Ein Wechseltest startete zweimal das lokale Fenster. Die kurze QSettings-Konstruktorform verwendete unter Windows trotz eingestelltem INI-Format die Registrierung. Die Anwendung gibt nun die Einstellungsinstanz an das gewählte Fenster weiter. Der Test verwendet eine eigene INI-Datei und prüft die Folge Einzelplatz, Serveranmeldung, Einzelplatz.

Die Trennung der Fenster verhindert einen impliziten lokalen Datenzugriff im Serverbetrieb. Eine explizite Sitzungstabelle ermöglicht den Widerruf bei Rollenänderungen. Die Prüfung des letzten Administrators erfolgt zusammen mit der Änderung in einer Transaktion. Eine PostgreSQL-Sperre serialisiert konkurrierende Verwaltungsänderungen.

Der Vergleich zweier gleichzeitig versendeter Deaktivierungsanfragen ergab genau einen erfolgreichen Schreibvorgang. Die zweite Transaktion erkannte das letzte aktive Administratorkonto und wurde zurückgerollt. Ein Test nur mit aufeinanderfolgenden Anfragen würde diesen Konkurrenzfall nicht abdecken.

## Isolierte Serverprüfung

Für den Windows-Test benötigte das PostgreSQL-Programm Leserechte am temporären Verzeichnis nach dem Abgeben von Administratorrechten. Das Hilfsprogramm räumt nur dem aktuellen Benutzer Zugriff auf sein neu erzeugtes Testverzeichnis ein. Es startet keinen Systemdienst. Der erfolgreiche Test mit PostgreSQL ergänzt die schnellen SQLite-Tests um Migrationen, Transaktionen und HTTP-Kommunikation.

## Glasdesign und administrative Freigaben

Ein Verlauf direkt am Hauptfenster veränderte die von Qt gemeldete Palettenfarbe. Das Hauptfenster verwendet deshalb die Grundfarbe und die Inhaltsflächen tragen die Verläufe. Im automatischen Modus liegt die Navigation über dem Inhalt. Der Test für schnelle Mausbewegungen stellt zuerst einen definierten Ausgangszustand her, da der Mauszeiger beim Start bereits über der Leiste stehen kann.

Ein Sperraufruf konnte ein Ereignis schreiben, obwohl die Freigabe bereits entfernt war. Der Server prüft jetzt die Freigabe in derselben Transaktion wie Löschung und Protokolleintrag. Der Regressionstest wiederholt den Sperraufruf und erwartet beim zweiten Mal HTTP 403.

## Bereitstellung im Ubuntu-Labor

Der Vagrant-Befehl war im laufenden Windows-Prozess nicht über PATH erreichbar. Der Aufruf über den vollständigen Programmpfad mit VAGRANT_CWD erreichte die vorhandene VM. Der Vagrant-Benutzer hatte keinen direkten Zugriff auf den Docker-Socket. Die Verwaltung erfolgt im Gast über sudo, ohne zusätzliche Gruppenmitgliedschaft.

Eine reine Statusabfrage im Gast prüft die Portweiterleitung und das Windows-Vertrauen nicht. Deshalb wurden die Verbindung mit der richtigen CA und die Ablehnung einer fremden CA sowie eines unpassenden Hostnamens vom Host aus geprüft. Eine getrennte Testinstanz verhinderte, dass ein fiktives Administratorkonto die persönliche Ersteinrichtung belegt. Bei der Wiederherstellung wurden persistente Inhalte verglichen und zwei vorbereitete Sitzungen ausdrücklich ausgeschlossen.

## DF-003: Rückkehr aus dem Administratorfenster

Das Backend war ein dem Hauptfenster zugeordnetes Top-Level-Fenster. Unter Windows bleibt ein solches Fenster vor seinem Besitzer. Die Schaltfläche **Backend** führte lediglich zur Kachelübersicht. Beim Schließen stieß die Anwendung die Sperrung an, stellte aber weder ein minimiertes Hauptfenster wieder her noch forderte sie dessen Aktivierung an.

Beide Fenster sind nun unabhängig. Die Rückkehr entfernt den minimierten Zustand und aktiviert das vorhandene Fenster ohne Seitenwechsel. Bis zum Abschluss des asynchronen Widerrufs verhindert die Fensterreferenz ein zweites Öffnen. Bei Abmeldung oder Programmende entfällt die Aktivierung.

Die Regressionstests prüfen die bisherige Ansicht, die persönliche Sitzung und die erneute Freigabe getrennt. Im nativen Windows-Lauf wurde zusätzlich geprüft, dass das wiederhergestellte Fenster nach Rückkehr und Fensterschließung aktiv ist.

## Versionskontrolle bei der Bereitstellung

Beim Update auf 0.3.0 meldete der Status-Endpunkt Erfolg, obwohl im laufenden Container und im neu gebauten Abbild noch 0.2.0 stand. Auf dem Gast enthielt die übertragene Paketdatei bereits 0.3.0. Das Archiv setzte ihren Änderungszeitpunkt auf null und die Dateigröße blieb gleich. Auch ein erster Build ohne Cache brachte keine Änderung. Nach Aktualisierung des Zeitstempels, erneutem Build und gezieltem Austausch des API-Containers war die Version korrekt. Eine Wiederverwendung des Build-Kontexts ist plausibel. Der genaue interne Mechanismus wurde nicht nachgewiesen. Künftig Quellstand, Abbild und laufenden Container getrennt vergleichen.

## Anmeldung und lokale Sperre bei Speicherfehlern

Der erste Test für DF-004 zeigte nach erfolgreicher Serveranmeldung nur die Anfrage an den Anmeldeendpunkt. Für DF-005 blieb der Client selbst nach bestätigter Abmeldung lokal angemeldet. In beiden Fällen hing die nächste Schutzmaßnahme vom Erfolg eines Speicherzugriffs ab.

Jetzt kann der Client den Widerruf mit dem gerade empfangenen Token über denselben HTTP-Transport anfordern. Desktop und Backend teilen sich den Sperrzustand der jeweiligen Sitzung. Jede neue Anmeldung erhält eine eigene Speicherkennung. Bleibt die Bereinigung offen, versucht derselbe Client sie vor dem nächsten Login erneut. Ein nicht angelegter Eintrag gilt erst dann als erledigt, wenn der Speicher seine Abwesenheit bestätigt.

Die acht Varianten in `test_vault_failure` kombinieren einen erreichbaren oder unterbrochenen Widerruf mit vier Speicherzuständen. Sie prüfen den Fehler vor dem Schreiben, nach dem Schreiben, beim Löschen und bei beiden Vorgängen. Die Tests kontrollieren die sichtbare Anmeldeseite, die gesperrten Folgeanfragen, die Fehlermeldungen und die erneute Anmeldung mit einer neuen Kennung.

Die erste Leseprüfung gehört noch zur Anmeldung. Gibt der Speicher nach erfolgreichem Schreiben keinen oder einen anderen Wert zurück, unterbleibt der Profilabruf. Der Client versucht einmal, die neue Sitzung mit dem gerade vom Server erhaltenen Token zu widerrufen. Dafür behält er keine zusätzliche Kopie über die Anmeldung hinaus. Der Test `test_first_vault_read` prüft auch, ob ein ausstehendes Löschen unabhängig vom Ergebnis des Widerrufs gemeldet wird.

## Zugriffsverlust bei geöffnetem Backend

Bei DF-006 reichte es nicht aus, nur die aktuelle Anfrage abzulehnen. Beide Fenster verwenden eigene Hintergrundaufträge. Deshalb prüfen sie den gemeinsamen Sitzungsstatus erneut, bevor sie Ergebnisse anzeigen. Ein Test hält eine Antwort aus der Verwaltung zurück, lässt im Hauptfenster die Sitzung ablaufen und gibt die Antwort erst danach frei. Die Anmeldeseite bleibt sichtbar und die zurückgehaltenen Daten gelangen nicht zur Anzeige.

Fehlermeldungen des Speichers und des HTTP-Transports können vertrauliche Inhalte enthalten. Der Client erzeugt eigene Meldungen und löst die bereinigten Fehler außerhalb der ursprünglichen Ausnahmebehandlung aus. Tests mit synthetischen Markern prüfen Meldung, Ausnahmeverkettung und Protokollausgabe.

## Rückmeldung nach einer unterbrochenen Änderung

Eine Zeitüberschreitung sagt nichts darüber aus, ob der Server eine Änderung gespeichert hat. Im Profil überschrieben Fehler beim anschließenden Abmelden den ursprünglichen Hinweis. In der Verwaltung ersetzte die Rückmeldung zur Sperre den Fehler. Beide Ergebnisse werden jetzt zusammen angezeigt. Das gilt auch, wenn beim Widerruf der Backend-Freigabe die Sitzung abgelaufen oder der lokale Eintrag verschwunden ist.

Eine erfolgreiche HTTP-Antwort kann unlesbares JSON oder einen unerwarteten Datentyp enthalten. Der Client prüft auf ein JSON-Objekt und bei der Kontoanlage zusätzlich auf eine ganzzahlige Kennung. Die Prüfung deckt keine vollständige inhaltliche Validierung aller Antwortfelder ab. Auch bei einem Serverfehler bleibt das Ergebnis einer Änderung offen. Lesezugriffe, An- und Abmeldung sowie die Anmeldung und Sperre der Verwaltung erhalten keinen Speicherhinweis.

Die Tests zählen die Schreibanfragen und prüfen, dass bei einem Abbruch keine Erfolgsmeldung ausgelöst wird. Der Verbindungstest lässt sich nach einer Zeitüberschreitung von Hand wiederholen. Der lokale Aufgaben-Editor behielt bei einem simulierten Fehler vor dem Schreiben den Entwurf bei. Erst der nächste Klick speicherte die überarbeitete Aufgabe einmal. Dafür war keine Änderung am Datenbankauftrag erforderlich.

## Freiwilliges Verlassen und sofortige Sperre

Der Escape-Hinweis verwies auf die Zurück-Schaltfläche. Diese schloss das Fenster über denselben Weg wie der Ablauf der Freigabe. Der Test mit geänderten Servereinstellungen zeigte deshalb keinen Bestätigungsdialog.

Beim freiwilligen Verlassen bleibt die Seite jetzt bis zur Entscheidung erhalten. Die Rückfrage läuft ohne eigene Ereignisschleife. Der Zeitgeber und die Sitzungsprüfung bleiben aktiv. Bei einer Sperre setzt die Verwaltung zuerst den Sperrzustand und schließt danach die Dialoge. So kann eine ausstehende Antwort die Seite nicht erneut anzeigen.

Die GUI-Tests prüfen Abbrechen und Verwerfen, die Rückkehr zum Arbeitsbereich, Escape, Fensterschließung, Rollenrechte und die Backend-Übersicht. Weitere Fälle simulieren Zeitablauf mit offenem Passwortdialog, Abmeldung, verweigerten Zugriff und Sitzungsverlust bei offener Rückfrage. Die Attrappe zählt Änderungsanfragen. Das Verwerfen sendet keine.

## Vollständigkeit einer Sicherungsserie prüfen

Ein vollständiges Manifest für einen einzelnen Arbeitsplatz verrät nicht, ob ein zweiter Arbeitsplatz fehlt. Der Prototyp vergleicht deshalb die gemeldeten Quellen mit einer getrennten Soll-Liste. Der Test entfernt nacheinander jede Quelle und prüft auch die umgekehrte Abweichung. Das Manifest muss zur betreffenden Quelle und zum vorgesehenen Lauf gehören.

Doppelte JSON-Schlüssel können beim Aufbau eines Wörterbuchs verloren gehen. Der Prüfer vergleicht daher bereits beim Einlesen die Anzahl der Schlüssel-Wert-Paare mit der Zahl der eindeutigen Schlüssel. Die Tests decken auch unterschiedlich geschriebene JSON-Escapes für denselben Schlüssel ab. Ob die angegebenen Prüfsummen zu den Nutzdaten passen, bleibt einer späteren Prüfung vorbehalten.

## Rechteentwurf beim Rollenwechsel

Der Wechsel per Pfeiltaste löste direkt den Neuaufbau der Berechtigungsliste aus. Damit verschwand die bisherige Auswahl, bevor das Backend den Entwurf prüfen konnte. Nun bleibt die angezeigte Rolle während der Rückfrage maßgeblich. Beim Zurückstellen des Auswahlfeldes sind dessen Signale kurz blockiert, damit keine zweite Rückfrage entsteht.

Ein Test ändert die Rechte der Rolle Mitarbeiter und wählt Teamleiter. Nach Abbrechen und ausdrücklich bestätigtem Speichern kontrolliert die HTTP-Attrappe Zielrolle und übertragene Rechte. Beim Verwerfen erscheinen ausschließlich die Rechte der Zielrolle. Weitere Fälle prüfen, dass Sperren, Zeitablauf, Abmelden und erkannter Zugriffsverlust die Rückfrage schließen. Der Wechsel arbeitet mit dem geladenen Rollenstand. Gleichzeitige Änderungen durch andere Administratoren waren nicht Teil der Prüfung.

## P0.3a – Sitzungsverlust und fehlende Rechte unterscheiden

Nach dem Sperren des Backends bleibt das eigene Profil erreichbar. Die Verwaltungsrouten weisen dieselbe Sitzung auch mit der alten Freigabe ab (403). Beim Entzug der Administratorrolle wird dagegen die bisherige Sitzung ungültig (401). Erst die erneute Anmeldung zeigt, ob die neue Rolle tatsächlich weniger darf. Deshalb prüfen wir beide Zustände und vergleichen nach jeder Ablehnung die synthetischen Tabellendaten.

## P0.3b – Fehlertexte an der Servergrenze

Im Anmeldetest enthielt eine simulierte Ausnahme ein synthetisches Kennwort. Der Testclient erhielt die Ausnahme trotz der vorhandenen Fehlerbehandlung für Datenbank- und Eingabefehler. Deshalb fängt die HTTP-Middleware unerwartete Ausnahmen vor Beginn der Antwort ab. Der feste Protokollhinweis bewahrt die Information, dass eine Anfrage fehlgeschlagen ist. Die genaue Ursache lässt sich daraus allein nicht ermitteln. Für die Diagnose müssen wir den Fehler mit Testdaten nachstellen.

## P0.3c – Welche Daten lädt die Übersicht?

Die lokale Übersicht zeigt Betreff, Absender, Datum und Lesestatus. Die SQLite-Abfrage lädt auch den Nachrichtentext. Deshalb erfasst die Datenschutzmatrix sowohl die sichtbaren Felder als auch die im Hintergrund gelesenen Inhalte. Der Bedarf an Volltext war zu diesem Zeitpunkt offen.

## P0.3d – Spaltenzugriffe der Übersicht prüfen

Ein markierter Nachrichtentext war im Datenstand des Hauptfensters vorhanden, obwohl die Oberfläche ihn nicht anzeigte. Ein zweiter Test erfasst über die SQLite-Schnittstelle die gelesenen Spalten. So fällt auch eine spätere Abfrage auf, die den Text erst nach dem Lesen verwirft. Die interne ID sortiert Nachrichten mit gleicher Empfangszeit und bleibt außerhalb der übergebenen Daten.

## P0.3e – Ticketverweise in der Übersicht

Erst ein Ticket mit gesetzten Verweisen zeigte im Hauptfenster, dass alle drei Fremdschlüssel im Speicher ankamen. Bei einem unverknüpften Ticket wären die Felder ohnehin leer gewesen. Der Test kontrolliert deshalb nach dem Öffnen des Fensters auch, dass die ursprünglichen Verweise in SQLite erhalten sind.

## P0.3f – Erledigte Aufgaben wechseln die Position

Die offene Aufgabe von B steht nach dem Erledigen der Aufgabe von A an erster Stelle. Der Test wählt deshalb anhand des fiktiven Namens und prüft vor der Bestätigung den Titel im Löschdialog. Nach dem Neustart vergleicht er auch die unveränderten Einträge von B.

## P0.4a – Gleiche Version, anderer Quellpfad

Die vorhandene Umgebung fand auch aus einem fremden Ordner den ursprünglichen Checkout. Beide Quellstände tragen die Version 0.3.0. Der Test vergleicht deshalb zusätzlich den geladenen Modulpfad. Früher übergab er dem Hauptfenster eine fertige Testdatenbank. Jetzt gibt er nur das temporäre Qt-Datenverzeichnis vor und prüft den von DeskFlow gewählten Dateipfad.

## P0.4b – Grenzen des simulierten Transports

Mit HTTPX MockTransport lässt sich beobachten, ob der Client nach einer Weiterleitung eine zweite Anfrage sendet. Die Zertifikatsprüfung findet bei diesem Testtransport nicht statt. Deshalb kontrollieren wir zusätzlich die Parameter beim Erzeugen des HTTPX-Clients und simulieren Fehler im Verbindungsdialog. Ob der eingesetzte Server die richtige Zertifikatskette liefert, bleibt im Labor zu prüfen.

## P0.4c – Welcher Code wurde gestartet?

Die Starttests setzen den Quellpfad des Worktrees ausdrücklich. Deshalb haben wir das Wheel zusätzlich in einer eigenen Umgebung installiert und außerhalb des Projektordners gestartet. Die Dateien stimmten mit dem vorgesehenen Commit überein. Für den Container braucht es einen eigenen Vergleich, weil der Docker-Build die Serverquellen direkt kopiert.

## Titellänge im lokalen Planer

Das Qt-Eingabefeld zählte UTF-16-Codeeinheiten. Bei 99 Buchstaben, einem Kalender-Emoji und einem weiteren Buchstaben kamen nur die ersten 99 Buchstaben in SQLite an. Die bestehende Titelprüfung erhielt bereits gekürzten Text. Ohne die vorzeitige Begrenzung im Feld kann sie den Entwurf zurückweisen. Nach Entfernen des letzten Buchstabens bleiben genau 100 Zeichen einschließlich des Emojis erhalten.

## Gleiche Länge, anderer Inhalt

Zwei fiktive Quellen liefern gleich lange Bytefolgen für denselben logischen Dateinamen. Der Test vertauscht eine davon. Die Metadatenprüfung bleibt erfolgreich, der Inhaltsabgleich erkennt die Abweichung anhand der Prüfsumme. Ob das Manifest selbst vertrauenswürdig ist, muss unabhängig geprüft werden.

# Entwicklungsstand nach 0.3.0 – Fehler und Prüfnachweise

Der Abgleich bis `7740093` verbindet die bisherigen Erfahrungsberichte mit [Fehlerliste](KNOWN_ISSUES.md), [Änderungsprotokoll](CHANGELOG.md) und [Roadmap](docs/ENTWICKLUNGSROADMAP.md). Die Commitangaben nennen den Stand mit dem jeweiligen Beleg. Historische Laborergebnisse gelten nur für die damals geprüfte Umgebung.

## Belege zu DF-001 bis DF-009

DF-001 und DF-002 stehen in [test_deskflow.py](tests/test_deskflow.py), DF-003 bis DF-009 in [test_remote.py](tests/test_remote.py). Im Projektverzeichnis lässt sich beispielsweise mit `python -m pytest -q tests/test_remote.py -k first_vault_read` die erste Leseprüfung mit Attrappen wiederholen.

| Fall | Entscheidende Beobachtung und Korrektur | Test und Commit | Grenze |
| --- | --- | --- | --- |
| DF-001 | Erst die Farbe des automatisch gefüllten Inhalts beseitigte die helle Fläche. | `test_navigation_surface` · `22f4b2f` | Geprüfte Größen und Farbschemata |
| DF-002 | Nach dem Aufnahmeabbruch blieb eine Datei gesperrt. Das Werkzeug wartet beim Schließen auf Hintergrundaufträge. | `test_demo_shutdown` · `22f4b2f` | Der Aufräumtest identifiziert den damaligen Sperrinhaber nicht. |
| DF-003 | Das abhängige Fenster verdeckte den Arbeitsbereich. Die Rückkehr aktiviert das unabhängige Hauptfenster. | `test_backend_window`, Fall `return` · `8e6dd46` | Fokus unter Windows separat prüfen. |
| DF-004 | Ein Schreibfehler übersprang den Widerruf. Auch bei gescheiterter erster Leseprüfung dient das gerade empfangene Token einmalig dem Widerruf. | `test_vault_failure`, `test_first_vault_read` · `ac48bf4` | Ohne Bestätigung kann die Serversitzung fortbestehen. |
| DF-005 | Ein Löschfehler verhinderte die lokale Abmeldung. Die Sperre erfolgt jetzt vor dem Löschversuch. | `test_vault_failure` · `ac48bf4` | Bereinigung über einen Neustart hinweg offen |
| DF-006 | Die Ablehnung einer Anfrage ließ die Verwaltung sichtbar. Der gemeinsame Sperrzustand verhindert auch die Anzeige verspäteter Antworten. | `test_backend_window`, Fälle `missing`, `read`, `expired`, `late` · `ac48bf4` | Erkennung beim nächsten betroffenen Zugriff |
| DF-007 | Die Sperrmeldung verdrängte den unklaren Speicherstand. Beide Hinweise bleiben erhalten. | `test_interrupted_change`, `test_uncertain_write`, `test_backend_window` mit `write_expired` · `bdfe920` | Vor erneutem Speichern den Serverstand prüfen. |
| DF-008 | Die Rückkehr nutzte den Sperrablauf und verwarf den Entwurf. Beim freiwilligen Verlassen fragt die Verwaltung jetzt nach. | `test_backend_window`, Fälle mit `dirty` · `0d754f4` | Eine Sicherheitssperre verwirft weiterhin sofort. |
| DF-009 | Die Rollenwahl baute die Liste zu früh neu auf. Erst nach der Entscheidung wechselt die angezeigte Rolle. | `test_role_change` · `28a69a4` | Parallele Änderungen anderer Administratoren offen |

## Weitere Fehler mit Auswirkungen auf Sicherheit und Daten

| Befund | Beleg und Ergebnis | Grenze |
| --- | --- | --- |
| Wiederholte Backend-Sperre erzeugte ein Ereignis ohne gültige Freigabe. | [test_server.py](tests/test_server.py), `test_backend_bound_to_personal_session` · `2a87972`. Die transaktionale Prüfung weist den zweiten Versuch mit 403 ab. | Der Statuscode allein zählt keine Audit-Einträge. |
| Interne Ausnahme mit Testkennwort erreichte die ASGI-Grenze. | `test_internal_error` in derselben Datei · `5e13b03`. Die Middleware liefert eine neutrale Antwort. Der Test kontrolliert auch Rücknahme des Testeintrags und Protokollausgabe. | Fehler nach Antwortbeginn und externe Protokolle offen |
| Die Mailübersicht las den Nachrichtentext mit. | `1ab61bf` begrenzt die Abfrage auf Anzeigefelder und Sortierung. Der Text fehlt im Fensterdatenstand. | Der gespeicherte Text bleibt erhalten. |
| Die Ticketübersicht übernahm drei ungenutzte Verweise. | `6a25c3a` übergibt nur Nummer, Titel und Status. Wie bei der Mailübersicht prüfen `test_overview_columns` und `test_overview_reads_local_metrics` in [test_deskflow.py](tests/test_deskflow.py) Spaltenzugriffe und Ergebnis. | Keine Löschung der Verknüpfungen |
| Qt kürzte Titel vor der Längenprüfung. | `test_planner_preserves_long_title` in derselben Datei · `730eeda`. 101 Zeichen bleiben zur Korrektur erhalten, 100 einschließlich Kalender-Emoji werden einmal gespeichert. | Lokale Aufgaben und Termine mit Qt ohne sichtbares Fenster |

## P0.4d – Das letzte vollständige Übertragungspaket erhalten

Das Öffnen von `local/deskflow.tar.gz` zum Schreiben kürzte das bisherige Archiv bereits vor der Prüfung der letzten Quelle. Eine fehlende Datei, ein symbolischer Link oder ein Schreibabbruch hinterließ damit ein unvollständiges Ergebnis. Zwei weitere Fälle blieben unbemerkt. Die feste Liste der Bereitstellungsdateien umging den Git-Index. Außerdem konnte ein beim Schreiben ausgelassener Eintrag trotz gültiger Prüfsumme des Teilarchivs fehlen.

Seit `b06cfef` prüft [package.py](deployment/package.py) die Auswahl im Git-Index und liest die zugelassenen Quellen vor dem Schreiben. Es vergleicht Namen und Inhalte im temporären Nachbararchiv mit den eingelesenen Daten. Erst danach ersetzt es das Ziel atomar und gibt die Prüfsumme aus.

`python -m pytest -q tests/test_package.py` prüft in einer künstlichen Git-Arbeitskopie den Erfolgsfall (`test_package`) und sechs Fehlerfälle (`test_package_preserves_previous`). Auch bei gesperrtem Ziel blieb das alte Archiv bytegleich. Ohne Vorgänger blieb das Verzeichnis bei Fehlern leer. Geprüft wurde unter Linux. Windows-Dateisperren, Stromausfall und tatsächliche Übertragung bleiben offen. Die Auswahl prüft keine lokalen Inhaltsänderungen gegen einen freigegebenen Commit.

## Erkenntnisse aus Entwicklung und Prüfablauf

- **Aufnahme und Bereinigung getrennt untersuchen.** Die feste Wartezeit führte zum Zugriff auf einen fehlenden Datenstand. Die spätere Dateisperre ist ein eigener Befund. Der historische Aufnahmebericht (`60b4a1e`) dokumentiert auch die fehlenden Schriftzeichen und die Grenzen der Ursachenanalyse.
- **Betriebsart im richtigen Profil prüfen.** Der kurze Einstellungsaufruf verwendete unter Windows die Registrierung. Mit weitergereichter Einstellungsinstanz prüft `test_mode_switch_without_data_transfer` in [test_deskflow.py](tests/test_deskflow.py) den Wechsel über eine temporäre INI-Datei (`22f4b2f`). Das ist kein Test eines echten Benutzerprofils.
- **Geladenen Stand ermitteln.** Der alte Container trotz erfolgreicher Statusantwort ist im Abschnitt „Versionskontrolle bei der Bereitstellung“ belegt (`7b38912`). Die interne Ursache bleibt offen. Beim Desktop zeigte ein identischer Versionsstring auf einen anderen Checkout. `test_application_starts` prüft den Modulpfad (`d50f5ac`). Der getrennte [Wheel-Vergleich](docs/TESTING.md#wheel-lokal-prüfen) prüft installierte Dateien (`da2afbe`). Keiner dieser Desktopnachweise prüft das laufende Serverabbild.
- **Aufgaben nach ID auswählen.** Schon der Neustarttest `test_planner_privacy` (`7e5c5d8`) musste die veränderte Sortierung berücksichtigen. Beim neuen Filter kann sogar derselbe Titel zu zwei IDs gehören. `test_task_filter` (`7740093`) prüft am Desktop, dass Bearbeiten und Löschen die sichtbare ID treffen. Nach Abschluss verschwindet die letzte überfällige Aufgabe und die Aktionen sind gesperrt. Der Filterwechsel selbst greift weder auf SQLite zu noch ändert er die Übersichtszähler. Das ist eine Vorsorgeprüfung der neuen Funktion. Eine frühere Fehlbuchung wurde dabei nicht beobachtet.

Künftig erhält jede reproduzierte Fehlerbehebung hier eine Notiz mit Symptom, Ursache oder offener Frage, reproduzierbarem Prüfweg, Korrektur, Ergebnis und verbleibender Grenze. Änderungen für Nutzer gehören zusätzlich ins Änderungsprotokoll, offene Einschränkungen und nachzuverfolgende Fälle in die Fehlerliste.

## Testumgebung beim Kalenderfilter

In der neuen Linux-Testumgebung ließ sich das Hauptfenster über den Quellpfad laden. Beim Programmstart fehlten jedoch die Paketmetadaten für die Versionsabfrage in `app.py`. Deshalb scheiterten `test_mode_switch_without_data_transfer`, `test_application_starts` und `test_planner_privacy` mit `PackageNotFoundError`. Nach der editierbaren Installation des lokalen Projekts ohne weitere Abhängigkeiten bestanden alle 246 Tests. Das war ein Einrichtungsfehler. Der separate Qt-Test `test_appointment_filter` prüft vorsorglich Tagesgrenzen und die Zuordnung gleichnamiger Termine. Der Lauf mit Qt ohne sichtbares Fenster ersetzt keine Windows-Prüfung.

## TLS-Testaufbau bei der Paketabnahme

Der erste lokale Positivtest scheiterte schon beim Handshake. Die Gegenprüfung mit dem Python-Standardkontext meldete die fehlende Schlüsselnutzung der künstlichen CA. Mit `keyUsage=critical,keyCertSign,cRLSign` wie im vorhandenen Labormuster gelang die Verbindung. Beim Aufbau des Ablaufzeitfalls verwarf OpenSSL 3.5.10 die Angabe `-days -1`. Erst explizite Gültigkeitsgrenzen am 1. und 2. Januar 2020 erzeugten den gewünschten abgelaufenen Testnachweis. Die korrigierte [Loopback-Prüfung](docs/TESTING.md#tls-auf-loopback) benötigte keine Änderung am Client und keine Abschaltung der Zertifikatsprüfung.

### DEV · 28.12.2026 · Start und Rückweg im PostgreSQL-Labor

Der erste Start von PostgreSQL 18.7 scheiterte nach dem Binden der Loopback-Adresse. Die Cloud verweigerte das Erstellen des Unix-Sockets. Für diesen temporären Cluster genügte es, Unix-Sockets abzuschalten und die von den Servertests verlangte Adresse 127.0.0.1 beizubehalten. Eine SQL-Verbindung bestätigte die Bindung. Beide [Laborläufe](docs/TESTING.md#postgresql-18-im-isolierten-linux-labor-am-28122026) bestanden alle 21 Servertests.

Der absichtliche Tabellenkonflikt in Revision 0002 war ein Negativtest. PostgreSQL nahm die unvollständige Änderung zurück. Nach einer erfolgreichen Migration sperrt DeskFlow dagegen den Downgrade. Für einen Versionswechsel bleibt daher ein separat geprüfter Rückweg aus einer Sicherung erforderlich. Im Labor trat kein DeskFlow-Fehler auf.

### DEV · 28.12.2026 · Tabellenvergleich im Rücksicherungslabor

Der erste Prüfversuch brach vor dem Dump ab. Das temporäre Prüfskript sortierte pauschal nach den ersten beiden Spalten und verlangte so eine Sortierung der JSON-Rechte in roles. PostgreSQL meldete UndefinedFunction. Für die fiktiven Referenzdaten genügte die erste Spalte mit eindeutigen Werten. Mit dieser Korrektur gelangen beide [Rücksicherungsläufe](docs/TESTING.md#postgresql-rücksicherung-im-isolierten-labor). Für mehrere Rollen pro Konto wäre bei membership der vollständige zusammengesetzte Schlüssel nötig. Die DeskFlow-Anwendung blieb unverändert.

### DEV · 28.12.2026 · Rechte nach einem Schemarückweg

Im [PostgreSQL-Labor](docs/TESTING.md#konkurrierender-rechteentzug-und-schemarückweg) wartete die zweite Verwaltungsanfrage nachweislich auf den Commit des Rechteentzugs und scheiterte danach mit 401. Der ältere, vollständig geprüfte Datenstand enthielt dagegen noch die frühere Administratorrolle. Der Entzug fand erst nach der Sicherung statt. Das ist eine zeitliche Grenze des Wiederherstellungspunkts. Leere Sitzungstabellen verhindern allein keine erneute Anmeldung mit alten Rechten. Das Ziel blieb isoliert. Vor einer Freigabe müssen spätere Änderungen zuverlässig abgeglichen werden.

### DEV · Quarantäneprüfung und temporärer SQLite-Bereich

Im ersten Lauf von `tests/test_quarantine.py` wurden die gültige Testquelle und der Versuch zum Transaktionsabbruch zu früh abgewiesen. Nach der Schemaerstellung durch SQLAlchemy meldete `PRAGMA database_list` neben main auch temp. Die Prüfung erwartete ausschließlich main. Sie akzeptiert jetzt zusätzlich die Kombination aus main und temp ohne Dateinamen und kopiert nur main. Eine ausdrücklich angehängte weitere Speicherdatenbank bleibt ausgeschlossen. Alle fünf Fälle bestanden anschließend, einschließlich des Fehlers beim zweiten Konto und des beobachteten Rollbacks. Der Nachweis betrifft das isolierte SQLite-Testmodell.

### DEV · 28.12.2026 · Fehler während der Quarantäne

Im [PostgreSQL-Test](docs/TESTING.md#postgresql-quarantäne-am-getrennten-testziel) wurde der zweite Kontowechsel absichtlich unterbrochen. Die Transaktion nahm auch die erste Sperre zurück. Der vollständige Rollback stellte damit den alten Rechtebestand wieder her. Deshalb muss die Zugriffsbarriere außerhalb dieser Transaktion bestehen bleiben. Im Labor wurde das Fehlerziel ohne API-Anbindung verworfen. Ein produktiver Freigabemechanismus ist weiterhin offen.

### 28.12.2026 · DEV · Windows-Pfad bei der Testsammlung

Im [ersten Windows-Lauf](https://github.com/svenschult/deskflow/actions/runs/52254728811/job/161594029966) auf `ffe076fc` gelangen Wheel-Installation, Vergleich aller 44 Paketdateien, Laden des Desktop-Einstiegs und die Prüfung des nativen Anmeldespeichers einschließlich Bereinigung. Die Testsammlung brach in `tests/test_backup_inventory.py:8` mit `ModuleNotFoundError: No module named 'tools'` ab.

Mit pytest 9.2.0 ließ sich die Ursache unter Linux am Windows-Pfad nachstellen. Bei `--override-ini` zerlegt pytest den Zeichenkettenwert für `pythonpath` mit `shlex.split`. Aus `D:\a\deskflow\deskflow` wurde dabei `D:adeskflowdeskflow`. Der Testaufbau verlor so die Verzeichnistrenner.

Nur der Aufruf von `python -m pytest` erhält jetzt die Projektwurzel über `PYTHONPATH`. Aus dem getrennten Arbeitsverzeichnis lud Python lokal `tools.backup_inventory` aus dem Repository und `deskflow` aus dem installierten Wheel. Die Paketprüfung läuft weiterhin mit `-I`. Die korrigierte Windows-Testsammlung und eine sichtbare Bedienprüfung sind damit noch offen.
