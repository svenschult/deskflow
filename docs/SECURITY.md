# DeskFlow – Sicherheitskonzept

## Lokaler Stand

0.2.0 verwendet lokale SQLite-Dateien und parametrisierte Abfragen. Es gibt keine serverseitigen Benutzerrollen. Der Zugriff auf Dateien und Sicherungen hängt vom Windows-Konto und den Dateirechten ab. Die Demo blendet lokale Daten nur aus. Keine gemeinsamen Personalakten in diesem Entwicklungsstand führen.

AGENTS.md, lokale Datenbanken samt Begleitdateien, Zugangsdaten und lokale Konfiguration bleiben außerhalb der Versionsverwaltung. Keine privaten Inhalte in Protokollen, Testdaten oder Screenshots veröffentlichen.

---

## Geplante Rollen und Berechtigungen

| Rolle | Zulässiger Umfang |
| --- | --- |
| Systemadministrator | Konten, Rollenzuweisungen und Betrieb verwalten. Keine pauschale Einsicht in Fachinhalte. |
| Zeiterfassungsadministrator | Arbeitszeiten, Anwesenheit, Freigaben und Exporte im zugewiesenen Bereich verwalten. |
| Teamleiter | Zugeordnete Teams koordinieren und Termine für deren Mitarbeiter erstellen. Private Einträge bleiben geschützt. |
| Projektleiter | Mitglieder, Meilensteine und Dokumentrechte in zugewiesenen Projekten verwalten. |
| Mitarbeiter | Eigene Einstellungen, Zeiten und Korrekturanträge bearbeiten sowie freigegebene Projekte und eigene Unterhaltungen nutzen. |

Mehrere Rollen pro Konto sind möglich. Eine Erlaubnis muss Aktion und konkretes Objekt gemeinsam abdecken. Wer Team A leitet und in Team B mitarbeitet, darf für Team B keine Leitungstermine anlegen. Ohne passende Freigabe verweigert der Server den Zugriff. Schutzregeln für private Daten und entzogene Mitgliedschaften haben Vorrang.

## Geplanter Ablauf

1. Anmeldung über einen Identitätsdienst mit OpenID Connect und PKCE vorsehen. Der Server prüft Aussteller, Zielgruppe, Gültigkeit und Sitzungsstatus. Nur HTTPS und WSS zulassen. Token im Betriebssystem-Anmeldeinformationsspeicher ablegen.
2. Serverseitig aktuelle Zuordnungen prüfen und Ergebnisse vor Suche, Zählung, Export oder Benachrichtigung filtern. Nur erforderliche Profilfelder ausgeben. Private Termine nur dem Eigentümer, Nachrichten und Anhänge nur berechtigten Gesprächsteilnehmern zugänglich machen.
3. Arbeitszeiten ausschließlich aus Buchungen und freigegebenen Korrekturen ableiten. Ein unsichtbarer Messengerstatus ändert die administrative Anwesenheitsübersicht nicht. Ein Online-Status erzeugt keine Buchung. Geburtstage nur nach Einwilligung anzeigen. Keine heimliche Aktivitätsüberwachung, Standortverfolgung oder Bildschirmaufzeichnung.
4. Dateien außerhalb öffentlicher Pfade unter erzeugten Kennungen verschlüsselt speichern. Größe und Typ prüfen, Anhänge nie automatisch ausführen. Jede Version beim Download erneut autorisieren. Bei Ausschluss auch indirekte Teamrechte für das Projekt sperren, Abonnements beenden und alte Links abweisen. Bereits heruntergeladene Kopien bleiben ein Restrisiko.
5. Rollenwechsel, Terminänderungen und Zeitkorrekturen mit Akteur, Zeitpunkt und Objekt nachvollziehbar erfassen. Zugriff auf die Historie beschränken. Keine Nachrichteninhalte oder Token in Betriebsprotokollen speichern. Aufbewahrung, Löschung und Wiederherstellung vor dem Pilotbetrieb festlegen.

## Geplante Google-Anbindung

Google OAuth 2.0 getrennt von der DeskFlow-Anmeldung behandeln. Je Funktion nur erforderliche Rechte anfordern. E-Mail-HTML bereinigen, externe Ressourcen und Tracking-Pixel blockieren. Automatisches Senden erfordert ausdrückliche Freigabe.
