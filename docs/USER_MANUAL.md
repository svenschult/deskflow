# Benutzerhandbuch

## Aufgaben und Termine im Einzelplatzbetrieb

- Wähle **Erstellen** und anschließend **Aufgabe** oder **Termin**. Die Änderungen erscheinen nach dem Speichern in der jeweiligen Liste und in der Übersicht.
- Wähle in **Aufgaben** oder **Kalender** einen Eintrag zum Bearbeiten oder Löschen. In der Aufgabenliste lassen sich offene Aufgaben abschließen. DeskFlow fragt vor dem Löschen nach einer Bestätigung.
- Die Kennzahlen und Schnellzugriffe der **Übersicht** öffnen den jeweiligen Bereich. **Strg + K** setzt den Fokus in die Suche nach Bereichen und Einträgen aus der Übersicht.
- Unter **Einstellungen** lässt sich der **Demonstrationsmodus** ausdrücklich aktivieren. Er blendet deine lokalen Einträge aus. In der Schnellerstellung angelegte Beispiele gelten bis zum Verlassen des Modus oder bis zum Beenden von DeskFlow. Die Einstellung selbst bleibt gespeichert.
- Im Profilmenü und in den **Einstellungen** kannst du das Farbschema wechseln und Animationen abschalten.

## Navigation und persönliche Einstellungen

Unter **Einstellungen** den Navigationsmodus wählen. **Automatisch** öffnet die Leiste nach kurzem Verweilen und schließt sie beim Verlassen. **Kompakt** zeigt nur Symbole, **Angeheftet** auch Beschriftungen. Die Schaltfläche in der Kopfzeile wechselt zwischen fester großer und kleiner Leiste. Die bisherige Auswahl bleibt erhalten. Neue Installationen starten automatisch mit der schmalen Leiste.

Bei geringer Fensterhöhe kannst du in der Seitenleiste scrollen. Die Einstellungen bleiben unten erreichbar. In der eingeklappten Leiste zeigt der Mauszeiger über einem Symbol den Namen des Bereichs.

**In Planung** kennzeichnet Platzhalter. Das gilt auch für Mitarbeiter, Teams, Zeiterfassung, Messenger, Projekte und Dokumente. Dort kannst du noch keine Daten eingeben oder teilen. Die E-Mail- und Ticketzähler der Übersicht zeigen lokale Werte. Es findet kein Google-Abgleich statt.

## Bei Problemen

Fehlt ein gespeicherter Eintrag, prüfe zuerst den Demonstrationsmodus. Für einen Screenshot den Modus einschalten und die angezeigten Inhalte auf private Angaben prüfen. Bei Datenbankfehlern hilft die [Installationsanleitung](INSTALLATION.md).

## Verbindung einrichten

Für DeskFlow-Lab zuerst den [Client mit dem öffentlichen CA-Zertifikat starten](DEPLOYMENT.md). Im Mehrbenutzerbetrieb `https://127.0.0.1:8443` verwenden. Die nachfolgenden Hinweise zur lokalen HTTP-Adresse betreffen die direkte Entwicklung ohne VM.

1. Im Einzelplatz unter **Einstellungen** die Schaltfläche **Einzelplatzbetrieb und Server einrichten** wählen.
2. **Mehrbenutzerbetrieb** auswählen, die Adresse prüfen und **Verbindung testen** wählen. Der Test fragt den Status ab und überträgt keine lokalen Einträge.
3. **Übernehmen** wählen. Der Wechsel schließt das lokale Fenster. Am Anmeldefenster die Adresse kontrollieren und nur bei einem vertrauenswürdigen Server Zugangsdaten eingeben.
4. Bei einem vorläufigen Passwort den bisherigen Wert und zweimal das neue Passwort eingeben. Anschließend erneut anmelden.

Die Kopfzeile zeigt den Verbindungszustand. Beim Verlust der Verbindung bleiben lokale Daten getrennt. Falls die Bestätigung einer Änderung ausbleibt, nach erneuter Anmeldung den gespeicherten Stand prüfen. Die Schaltfläche **Betriebsart und Server** steht auch vor der Anmeldung zur Verfügung. Dort lässt sich der Einzelplatz ausdrücklich wieder auswählen.

## Eigenes Konto

Unter **Einstellungen** mit **Mein Profil** Anzeigenamen oder E-Mail-Adresse ändern. Das Feld für die E-Mail-Adresse darf leer bleiben. **Passwort ändern** beendet die bestehenden Sitzungen des Kontos. **Abmelden** führt zur Anmeldung zurück. Darstellung und Animationen lassen sich auch im Serverfenster ändern.

## Konten verwalten

Als Systemadministrator **Backend** öffnen. Beim ersten Mal das persönliche Passwort bestätigen und ein anderes Administratorpasswort mit mindestens 15 Zeichen festlegen. Danach genügt innerhalb der persönlichen Sitzung das Administratorpasswort. Unter **Sicherheit** lässt es sich ändern. **Zurück zum Arbeitsbereich**, **Sperren** und das Schließen über die Titelleiste führen zur zuletzt geöffneten persönlichen Ansicht zurück. Die Anmeldung bleibt bestehen. Für das nächste Öffnen ist das Administratorpasswort erneut erforderlich.

Bei ungespeicherten Änderungen an Rollenrechten oder Servereinstellungen fragt DeskFlow vor der Rückkehr zum Arbeitsbereich, beim Schließen des Backend-Fensters und beim Wechsel zur Backend-Übersicht nach. **Abbrechen** ist vorausgewählt und erhält die Eingaben. **Verwerfen** verlässt die Ansicht ohne Speichern. **Escape** wirkt zunächst auf einen offenen Dialog. Außerhalb eines Dialogs löst die Taste die Rückkehr aus, sofern keine Anfrage läuft.

Beim direkten Rollenwechsel bleibt die bisherige Rolle mit ihren Änderungen ausgewählt, bis Sie **Verwerfen** wählen. **Abbrechen** erhält die Auswahl. Sie können den Entwurf danach mit **Berechtigungen speichern** für die bisherige Rolle bestätigen. Wenn Sie alle Änderungen zurücknehmen, erfolgt der Rollenwechsel ohne Rückfrage.

**Sperren**, Abmelden, Ablauf der Freigabe und erkannter Zugriffsverlust beenden die Verwaltung sofort. Auch eine offene Rückfrage hält die Sperre nicht auf. Ungespeicherte Eingaben werden nicht wiederhergestellt. Fehlt bei der Rückkehr die Serverbestätigung, ist das Fenster lokal gesperrt. Die Freigabe kann bis zum serverseitigen Ablauf gültig bleiben.

**Benutzer- und Mitarbeiterverwaltung** auswählen. Mit **Sitzungen widerrufen** lässt sich das ausgewählte Konto auf allen Geräten abmelden. Nach Benutzername oder Anzeigename suchen und die Liste nach Rolle oder Aktivstatus filtern. Die Tabelle zeigt das Erstellungsdatum und die letzte Anmeldung in der lokalen Zeitzone.

- **Konto erstellen** erfordert einen Benutzernamen, Anzeigenamen, mindestens eine Rolle und ein individuelles Erstpasswort. Dieses über einen getrennten sicheren Kanal übergeben. Das Erstpasswort ist 24 Stunden gültig.
- Für **Konto bearbeiten** eine Zeile auswählen. Das Kontrollfeld **Konto aktiv** steuert die Sperrung. Mehrere Rollen können gleichzeitig ausgewählt werden. Beim Speichern enden die Sitzungen dieses Kontos.
- **Passwort zurücksetzen** vergibt für ein anderes Konto ein vorläufiges Passwort mit denselben Wechselregeln. Das bisherige Passwort wird nie angezeigt.
- Vor einer Änderung am letzten Administrator zuerst ein weiteres Administratorkonto einrichten, dessen Passwort wechseln und die Anmeldung prüfen.

## Rollen und Serververwaltung

Unter **Rollen** eine Rolle wählen. Die Grundrechte und die Systemrolle sind geschützt. Änderungen an Fachrechten nach Prüfung bestätigen. Betroffene Sitzungen werden widerrufen. Mit „vorbereitet“ bezeichnete Rechte können Platzhalter sichtbar machen. Es stehen dadurch noch keine gemeinsamen Fachdaten zur Verfügung.

Unter **Serververwaltung** den Anzeigenamen des Servers und die Sitzungsdauer von einer bis acht Stunden festlegen. Jede gespeicherte Änderung beendet alle Sitzungen. **Sicherheitsprotokoll** zeigt die letzten 100 Ereignisse anhand von Konto- und Zielnummern.

## Rollen mit fiktiven Konten prüfen

1. Ein Testkonto mit der Rolle Mitarbeiter anlegen und dessen Erstpasswort ändern. Die Benutzerverwaltung darf nach der Anmeldung nicht angeboten werden.
2. Als Administrator zusätzlich Teamleiter zuweisen. Das Testkonto erneut anmelden. Die Navigation enthält jetzt den Bereich Teams als Platzhalter.
3. Die Zusatzrolle entfernen. Nach der nächsten Serverprüfung muss die bisherige Sitzung ungültig sein. Nach erneuter Anmeldung fehlt der Bereich Teams.
4. Das Testkonto deaktivieren und die Ablehnung der Anmeldung prüfen. Danach bei Bedarf wieder aktivieren. Für den Nachweis der serverseitigen Ablehnung direkter API-Zugriffe die [Tests](TESTING.md) ausführen.
