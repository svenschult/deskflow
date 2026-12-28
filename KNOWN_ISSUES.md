# Bekannte Fehler und Einschränkungen

## Aktuelle Einschränkungen

Bei unterbrochener Verbindung kann das Backend eine Sperrung lokal durchführen, ohne den Server zu erreichen. Die serverseitige Freigabe endet spätestens mit ihrem Zeitlimit. Längeres Lesen ohne Verwaltungsanfrage zählt als Inaktivität. Nicht gespeicherte Eingaben können beim Sperren verloren gehen.

| Bereich | Stand | Nächste Prüfung |
| --- | --- | --- |
| Serverbetrieb | Der Umfang ist auf Konten, Rollen, Konfiguration und Sicherheitsereignisse beschränkt. | Fachrechte vor jeder zukünftigen Objektfreigabe mit realen Zuordnungen testen. |
| Verbindungsabbruch | Ein nicht zugestellter Widerruf kann die Sitzung bis zum Ablauf auf dem Server gültig lassen. | Vor einem Pilotbetrieb zusätzliche Sitzungsverwaltung und Wiederverbindung prüfen. |
| Betrieb | Der automatische Wiederanlauf wurde geprüft. UFW war bei der Einrichtung inaktiv. | Weitere Serverhärtung und automatische Zertifikatserneuerung planen. |
| Containeraktualisierung | Der erste Build für 0.3.0 enthielt trotz erfolgreicher Statusantwort den alten Paketstand. | [Versionskontrolle und Abhilfe](docs/DEPLOYMENT.md) bei jeder Aktualisierung anwenden. |
| Testwerkzeug | Starlette meldet beim TestClient eine Abkündigung der HTTPX-Integration. | Testtransport vor einer Umstellung der Abhängigkeiten prüfen. |

<a id="df-001"></a>
## DF-001: Helle Fläche in der dunklen Navigation

| Merkmal | Wert |
| --- | --- |
| Betroffen | 0.2.0 |
| Priorität | Niedrig |
| Auswirkung | Optische Abweichung unterhalb der Navigationsschaltflächen |
| Status | In 0.3.0 behoben |

Das automatisch gefüllte Inhaltswidget behielt die helle Standardfarbe. Eine explizite Regel im zentralen Designsystem legt die Oberflächenfarbe für Inhalt und sichtbaren Ausschnitt fest. Geprüft wurden beide Farbschemata, beide Leistenbreiten und unterschiedliche Fensterhöhen. Die [aktuelle Aufnahme](docs/uebersicht-dunkel.png) zeigt das Ergebnis.

<a id="df-002"></a>
## DF-002: Verbliebene temporäre Demo-Datenbank

| Merkmal | Wert |
| --- | --- |
| Betroffen | Lokale Screenshot-Erstellung für 0.2.0 |
| Priorität | Niedrig |
| Status | Lokale Bereinigung abgeschlossen, ursprünglicher Sperrinhaber unbekannt |

Die isolierte Datei enthielt nur die Demo-Einstellung. Keine Fachtabelle enthielt Einträge. Es gab keine SQLite-Begleitdateien. Nach ausdrücklicher Freigabe und erneuter Prüfung auf exklusiven Zugriff wurde nur die identifizierte Datei entfernt und ihr Fehlen geprüft. Produktive Daten blieben unverändert. Der [technische Bericht](LEARNINGJOURNEY.md) beschreibt die Grenzen der Ursachenanalyse.

<a id="df-003"></a>
## DF-003: Rückkehr aus dem Backend

| Merkmal | Wert |
| --- | --- |
| Betroffen | 0.3.0 vor Freigabe, Fensterverwaltung unter Windows |
| Priorität | Hoch |
| Auswirkung | Der persönliche Arbeitsbereich konnte hinter dem Backend oder minimiert bleiben. |
| Status | In 0.3.0 behoben und unter Windows geprüft |

Der Rückweg aktiviert die bestehende Ansicht und widerruft die administrative Freigabe. Bei fehlender Verbindung bleibt die oben genannte Einschränkung zum Widerruf bestehen.

## DF-004: Serversitzung nach fehlgeschlagener Speicherung

In 0.3.0 konnte der Server eine Sitzung anlegen, deren Token der Client anschließend nicht speichern konnte. Der Schreibaufruf lag vor der Fehlerbehandlung. Die Sitzung konnte bis zum Ablauf bestehen bleiben. Im Entwicklungszweig versucht der Client den Widerruf unmittelbar mit dem gerade empfangenen Token. Die Anmeldung bleibt gesperrt. Mit simuliertem Speicher und HTTP-Dienst geprüft. Ein fehlgeschlagener Widerruf bleibt als Betriebsrisiko bestehen.

## DF-005: Lokale Sitzung nach Löschfehler weiter aktiv

In 0.3.0 verhinderte ein Fehler beim Löschen des Tokens das Zurücksetzen des lokalen Anmeldestatus. Im Entwicklungszweig sperrt DeskFlow die Sitzung einschließlich des zugehörigen Backend-Zugangs vor dem Speicherzugriff. Mit bestätigtem und ausgebliebenem Serverwiderruf im simulierten Desktopablauf geprüft. Der Client merkt sich die betroffene Eintragskennung nur bis zum Ende seiner eigenen Laufzeit. Die Bereinigung über einen Neustart hinweg und die Prüfung am echten Windows-Anmeldespeicher stehen aus.

## DF-006: Verlorener Zugriff bei laufender Sitzung

Die Nachprüfung des Entwicklungsstands nach DF-004 und DF-005 zeigte, dass bei einem Lesefehler oder fehlenden Token der gemeinsame Anmeldestatus aktiv bleiben konnte. Eine bereits geöffnete Verwaltung konnte weiterhin Daten anzeigen. Im korrigierten Entwicklungszweig beenden beide Fenster den geschützten Zugriff bei der nächsten betroffenen Anfrage. Ohne lesbares Token ist ein Widerruf auf dem Server nicht bestätigt. Die Sitzung kann dort bis zum Ablauf gültig bleiben. Mit simuliertem Lesefehler, fehlendem Eintrag, Status 401 und verzögerter Antwort geprüft.

## DF-007: Unklarer Speicherstand nach Verbindungsabbruch

Im Entwicklungsstand `ac48bf4` ersetzte die Meldung über die Backend-Sperre oder den fehlenden Serverwiderruf die ursprüngliche Fehlermeldung. Nach einer unterbrochenen Profil- oder Kontenänderung war dadurch nicht erkennbar, dass die Änderung bereits gespeichert sein konnte. Im Zweig `fix/verbindungsfehler` bleiben beide Hinweise erhalten. Geprüft wurden simulierte Abbrüche, Zeitüberschreitungen, HTTP 503, ungültiges JSON, unerwartete Antworttypen und ein Sitzungsverlust beim Widerruf der Backend-Freigabe. Den tatsächlichen Stand müssen Nutzer vor einer erneuten Änderung prüfen.

## DF-008: Ungespeicherte Änderungen beim Verlassen des Backends

Im Stand `bdfe920` schloss „Zurück zum Arbeitsbereich“ das Backend trotz geänderter Servereinstellungen ohne Rückfrage. Der Entwicklungszweig `fix/sperrhinweise` fragt vor dem freiwilligen Verlassen bei geänderten Servereinstellungen oder Rollenrechten nach. Mit Qt ohne sichtbares Fenster und simulierten Antworten geprüft. Bei einer Sicherheitssperre gehen ungespeicherte Eingaben weiterhin verloren. Der direkte Rollenwechsel wird unter DF-009 behandelt.

## DF-009: Verlust geänderter Berechtigungen beim Rollenwechsel

Im Stand `8c4fc81` ersetzte die Auswahl einer anderen Rolle die geänderte Rechteauswahl sofort. Im Entwicklungszweig `fix/rollenwechsel` lässt sich der Wechsel abbrechen oder der Entwurf ausdrücklich verwerfen. Der Wechsel selbst speichert nichts. Bei einer Sicherheitssperre werden Entwürfe weiterhin verworfen. Die Prüfung erfolgte mit simulierten Serverantworten und Qt ohne sichtbares Fenster.
