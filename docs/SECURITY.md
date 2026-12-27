# Sicherheitskonzept

## Geltungsbereich

DeskFlow 0.3.0 ist eine Vorabversion für fiktive Testkonten. Die [offenen Betriebsaufgaben](ENTWICKLUNGSROADMAP.md#p0-vor-dem-produktivbetrieb) sind vor einem Produktiveinsatz zu berücksichtigen. Eine unabhängige Sicherheits- oder Datenschutzprüfung liegt nicht vor. Das lokale Windows-Konto und die Dateirechte schützen SQLite und Sicherungen. Der Demonstrationsmodus blendet lokale Daten nur aus. Es gibt keine automatische Übertragung an den Server.

## Anmeldung und Sitzungen

- Das erste Administratorkonto entsteht über die lokale Konsole mit Datenbankzugang. Eine Transaktionssperre schützt die einmalige Einrichtung.
- Passwörter mit 15 bis 256 Zeichen werden über argon2-cffi als Argon2id-Hashes mit individuellem Salt gespeichert. Vorläufige Passwörter gelten 24 Stunden. Bis zum Wechsel sind nur die Abfrage des Wechselbedarfs, der Wechsel selbst und die Abmeldung erlaubt.
- Falsche Anmeldedaten, unbekannte und deaktivierte Konten sowie gedrosselte Anmeldungen liefern dieselbe Ablehnung. Bei unbekannten Konten erfolgt ebenfalls eine Hashprüfung. Nach fünf Fehlversuchen je Kontoname oder 30 je Quelladresse greift eine Sperre für den Rest des 15-Minuten-Fensters. Hinter einem Proxy kann eine gemeinsame Quelladresse mehrere Nutzer betreffen.
- Pro Anmeldung entstehen 32 zufällige Bytes für ein undurchsichtiges Token. PostgreSQL speichert dessen SHA-256-Prüfwert. Der Windows-Client verwendet einen eigenen Eintrag im Anmeldeinformationsspeicher je Sitzung. Keine Speicherung in QSettings. Eine Sitzung gilt standardmäßig acht Stunden.
- Jede geschützte Anfrage prüft Sitzung, Ablauf und Aktivstatus. Die Berechtigungen werden aus den aktuellen Rollen gelesen. Änderungen an Konto, Passwort, Rollenzuweisung und Fachrechten widerrufen betroffene Sitzungen. Änderungen der Serverkonfiguration widerrufen alle Sitzungen.
- Bei normaler Abmeldung entfernt der Client den lokalen Eintrag und fordert den Widerruf an. Bei Netzverlust kann der Widerruf ausbleiben. Nach einem Prozessabbruch können verwaiste Einträge im Betriebssystem verbleiben. Der Server prüft den Ablauf unabhängig davon.

Technische Orientierung bieten die OWASP-Hinweise zu [Passwortspeicherung](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) und [Sitzungsverwaltung](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).

## Berechtigungen

Alle Rollen enthalten die Übersicht, das eigene Profil und die Passwortänderung. Eigene Profiländerungen verwenden die Konto-ID der Sitzung. Zusätzliche Eingabefelder für Rollen oder fremde IDs werden abgelehnt. Systemrechte sind ausschließlich der geschützten Systemrolle vorbehalten. Mindestens ein aktiver Administrator mit abgeschlossenem Passwortwechsel muss erhalten bleiben.

| Rolle | Zulässiger Umfang |
| --- | --- |
| Systemadministrator | Konten, Rollenzuweisungen und Betrieb verwalten. Keine pauschale Einsicht in Fachinhalte. |
| Zeiterfassungsadministrator | Arbeitszeiten, Anwesenheit, Freigaben und Exporte im zugewiesenen Bereich verwalten. |
| Teamleiter | Zugeordnete Teams koordinieren und Termine für deren Mitarbeiter erstellen. Private Einträge bleiben geschützt. |
| Projektleiter | Mitglieder, Meilensteine und Dokumentrechte in zugewiesenen Projekten verwalten. |
| Mitarbeiter | Eigene Einstellungen, Zeiten und Korrekturanträge bearbeiten sowie freigegebene Projekte und eigene Unterhaltungen nutzen. |

Mehrere Rollen pro Konto sind möglich. Eine Erlaubnis muss Aktion und konkretes Objekt gemeinsam abdecken. Wer Team A leitet und in Team B mitarbeitet, darf für Team B keine Leitungstermine anlegen. Ohne passende Freigabe verweigert der Server den Zugriff. Schutzregeln für private Daten und entzogene Mitgliedschaften haben Vorrang.

Nur die Konten-, Konfigurations- und Sicherheitsfunktionen sind im Serverbetrieb umgesetzt. Die Fachrechte im [Berechtigungskatalog](../src/deskflow/permissions.py) bereiten alle 16 Bereiche vor. Die Prüfung von Team- und Projektzuordnungen ist als isolierte Regel getestet. Es gibt noch keine entsprechenden Ressourcen. Für künftige Zugriffe sind konkrete Objektzuordnungen serverseitig zu laden und auch bei Suche, Export und Benachrichtigungen zu prüfen.

## Zusätzliche Backend-Freigabe

Nur Systemadministratoren mit entsprechenden Rechten können das Backend freigeben. Die Ersteinrichtung verlangt eine reguläre Sitzung und erneut das persönliche Passwort. Beide Passwörter müssen verschieden sein. Der separate Argon2id-Prüfwert mit individuellem Salt gehört zum Konto. Es gibt kein Standardpasswort. Fünf Fehlversuche innerhalb eines 15-Minuten-Fensters blockieren weitere Versuche bis zum Fensterende. Anmeldeereignisse werden protokolliert.

Die zusätzliche Freigabe bleibt im Arbeitsspeicher des Clients. Der Server bindet ihren SHA-256-Prüfwert an genau eine persönliche Sitzung. Er prüft für jede Verwaltungsanfrage Sitzung, Rolle, Recht und Freigabe. Nach fünf Minuten ohne autorisierte Verwaltungsanfrage oder spätestens nach 15 Minuten ist eine erneute Freigabe nötig. Abmeldung, Rollenentzug und Deaktivierung entziehen mit der regulären Sitzung auch die Freigabe. Ein Wechsel des Administratorpassworts ersetzt bisherige Freigaben. Die [Wiederherstellung](INSTALLATION.md) setzt vertrauenswürdigen Konsolenzugriff voraus.

Zwei Passwörter sind keine Mehrfaktor-Authentifizierung. Wer vor der Ersteinrichtung das persönliche Passwort kontrolliert, kann die Einrichtung übernehmen. Deshalb den Zugang unmittelbar nach Vergabe der Rolle einrichten. Bei Netzverlust kann der Server die manuelle Sperre erst nach Ablauf der Frist garantieren. Proxy-Protokolle dürfen weder Autorisierungsheader noch den zusätzlichen Backend-Header oder Anfrageinhalte speichern.

## Kommunikation und Betrieb

HTTP ist für lokale Entwicklung auf Loopback beschränkt. Der Client folgt keinen Weiterleitungen, übernimmt keine automatischen Proxy-Einstellungen und prüft externe HTTPS-Zertifikate. Die Verbindungsfrist beträgt vier Sekunden, die sonstigen HTTP-Zeitgrenzen jeweils acht Sekunden. Für PostgreSQL außerhalb von localhost ist eine geprüfte TLS-Verbindung erforderlich. Die Compose-Instanz ist eine Entwicklungsdatenbank. Vor einem produktiven Betrieb getrennte Datenbankrollen für Migration und Laufzeit, überwachte Sicherungen sowie eine Begrenzung der Anfragengröße einrichten.

Keine Passwörter, Token, Datenbankadressen mit Zugangsdaten oder fachlichen Inhalte protokollieren. Die Startbefehle deaktivieren Uvicorn-Zugriffsprotokolle, damit Suchbegriffe nicht in URLs protokolliert werden. Reverse-Proxys müssen dieselbe Vorgabe erfüllen. Lokale Konfiguration, Schlüssel und Datenbanken bleiben außerhalb von Git.

## Sicherheitsgrenzen des Ubuntu-Labors

Die [Laborinstallation](DEPLOYMENT.md) erzeugt zufällige Kennwörter für PostgreSQL, Migration und Laufzeit im Gast. Das Verzeichnis `/opt/deskflow/private` ist nur root zugänglich (0700). Schlüssel und PostgreSQL-Kennwort haben Modus 0600. Die beiden Kennwortdateien für den jeweiligen Python-Prozess und die Datenbankinitialisierung verwenden 0640. Die Container erhalten einzelne schreibgeschützte Bind-Mounts. Der private CA-Schlüssel verbleibt im Gast. Nur das öffentliche CA-Zertifikat wird über SSH für den Client übernommen. Windows erhält keinen globalen Vertrauenseintrag.

Die CA gilt 730 Tage, Dienstzertifikate jeweils 180 Tage. Erneuerung und Austausch sind manuell zu planen. Bei kompromittiertem Gast auch die CA ersetzen. Der Vagrant-Zugang mit sudo und die Integrität des Windows-Kontos sind Vertrauensvoraussetzungen. UFW war bei der Prüfung inaktiv. Die Begrenzung auf den Host hängt von VirtualBox-NAT und den Loopback-Bindungen ab. SSH erlaubt Schlüsselanmeldung, keine direkte Root- oder Passwortanmeldung.

API und Proxy verwenden schreibgeschützte Dateisysteme ohne Linux-Capabilities. Kein Dienst erhält den Docker-Socket. Nginx protokolliert keine Zugriffe und begrenzt Anfragen auf 128 KiB. Die API wertet keine weitergereichten Client-IP-Header aus. Die quellbezogene Anmeldedrosselung kann dadurch mehrere Nutzer des Proxys gemeinsam betreffen.

## Aufbewahrung und Löschung

| Daten | Umgesetzte Regel | Vor produktiver Nutzung |
| --- | --- | --- |
| Sitzung | Widerruf löscht den Datensatz. Erfolgreiche Anmeldungen entfernen abgelaufene Sitzungen. | Regelmäßige Bereinigung auch ohne Anmeldungen vorsehen. |
| Anmeldeversuche | Abgelaufene Zähler werden bei der nächsten Anmeldung entfernt. | Missbrauchsschutz auf tatsächliche Netzstruktur abstimmen. |
| Sicherheitsereignisse | Zeitpunkt, Ereignis, beteiligte Konto-IDs und gegebenenfalls Rollenänderungen. Die Anzeigegrenze ist keine Löschfrist. | Zweck, Zugriff, Manipulationsschutz, Löschfrist und automatische Bereinigung festlegen. |
| Konten und Sicherungen | Deaktivierung sperrt das Konto. Es findet keine automatische Löschung statt. | Löschung oder Anonymisierung, gesetzliche Pflichten und Ablauf von Sicherungen dokumentieren und testen. |

## Spätere Module

Geburtstagsbenachrichtigungen und öffentliche Anwesenheit bleiben standardmäßig deaktiviert. Geburtsjahr und Alter werden nicht allgemein angezeigt. Persönliche Benachrichtigungen sind gesondert einstellbar. Arbeitszeit entsteht aus Buchungen und autorisierten Korrekturen. Der persönliche Messengerstatus darf die administrative Zeitverwaltung nicht verändern. Keine heimliche Aktivitätsüberwachung, Standortverfolgung oder Bildschirmaufzeichnung.

Private Termine und persönliche Nachrichten bleiben auf berechtigte Personen beschränkt. Anhänge und Dokumentversionen benötigen geschützte Ablage, Typ- und Größenprüfung und erneute Autorisierung beim Abruf. Beim Projektentzug sind auch indirekte Rechte und aktive Abonnements einzubeziehen. Bereits heruntergeladene Kopien bleiben ein Restrisiko.

Die zentrale Sitzungsprüfung kann künftig vor der Tokenausgabe um Mehrfaktor-Authentifizierung und eine geprüfte externe Identität erweitert werden. MFA und Single Sign-on sind noch nicht implementiert.

Google OAuth 2.0 getrennt von der DeskFlow-Anmeldung behandeln. Je Funktion nur erforderliche Rechte anfordern. E-Mail-HTML bereinigen, externe Ressourcen und Tracking-Pixel blockieren. Automatisches Senden erfordert ausdrückliche Freigabe. Google-Zugänge werden getrennt je internem Konto verwaltet.
