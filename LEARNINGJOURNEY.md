# DeskFlow – Lern- und Entwicklungsdokumentation

## Ziel dieses Dokuments

Die technischen Entscheidungen hinter den Entwicklungsständen festhalten.

---

# Version 0.1.0 – Oberfläche

## Gelernt

Eine gemeinsame Quelle für Farben und Abstände erleichtert den Wechsel zwischen hellem und dunklem Modus.

## Technische Inhalte

PySide6, SVG-Liniensymbole, zentrale Übergänge und QSettings.

## Erkenntnisse

Auch laufende Animationen müssen beim Abschalten ihren Endzustand erreichen.

---

# Version 0.2.0 – Lokale Daten

## Gelernt

Dauerhafte Daten erfordern Tests über das Schließen einer Verbindung und den Neustart der Anwendung hinweg.

## Technische Inhalte

SQLite-Transaktionen, versionierte Migrationen, Qt-Threadpool und Signale.

## Erkenntnisse

Eine fehlgeschlagene Migration muss den vorherigen Zustand erhalten. Fiktive Einträge brauchen eine von lokalen Daten getrennte Lebensdauer.

---

# Version 0.2.0 – Navigation

## Erkenntnisse

Mit 16 Zielen reicht die minimale Fensterhöhe für eine starre Liste nicht aus. Ein eigener Scrollbereich hält die Einstellungen erreichbar und bringt über die Suche gewählte Ziele ins Blickfeld.

---

# Version 0.2.0 – Automatisierte Screenshots unter Windows

## Bestätigter Ablauf und Ursache

Das Aufnahmeskript legte eine temporäre SQLite-Datenbank an und aktivierte den Demonstrationsmodus. Beim Öffnen startete das Hauptfenster zusätzlich seine eigene asynchrone Datenbankinitialisierung über einen `DatabaseJob` im Qt-Threadpool. Erst wenn das Fenster das Ergebnis verarbeitet hat, steht der geladene Datenstand in `snapshot` bereit.

Der erste Versuch wartete nach dem Anzeigen des Fensters pauschal 900 Millisekunden. Danach war `snapshot` noch `None`. Der Zugriff auf `snapshot.demo` löste einen `AttributeError` aus. Damit scheiterte die Vorbereitung der Aufnahme bereits vor dem ersten Aufruf von `grab()`. Die feste Wartezeit garantierte keinen abgeschlossenen Anwendungsstart.

Beim anschließenden Aufräumen verweigerte Windows das Löschen von `demo.sqlite3` wegen einer Dateisperre (`WinError 32`). Die Datei blieb lokal zurück. Siehe [DF-002](KNOWN_ISSUES.md#df-002).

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
