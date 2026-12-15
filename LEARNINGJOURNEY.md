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
