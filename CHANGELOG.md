# Änderungen

## 0.3.2.1

- Kategorien als aufklappbare Abschnitte im selben Formular; ein einziger nativer „Speichern“-Button übernimmt alle Änderungen direkt.
- Kategorienmenü, „Auswahl prüfen“ und zusätzliches Bestätigungsfenster entfernt.
- Schnellauswahl und Einzelauswahl je Kategorie werden gemeinsam beim Speichern angewendet.

## 0.3.2

- Ein echter Formular-Button „Auswahl speichern“ übernimmt die Sensorauswahl im abschließenden Dialog.
- „Auswahl prüfen“ öffnet die Zusammenfassung mit Anzahl aktiver Kategorien und ausgewählter Sensortypen; vorher werden keine Änderungen gespeichert.

## 0.3.1

- Schnellauswahl „Alle auswählen“ und „Alle abwählen“ in jedem Kategoriedialog, bei Einrichtung und in den Hub-Optionen.
- Die aktualisierte Auswahl wird vor dem abschließenden Speichern angezeigt und kann einzeln angepasst werden.

## 0.3.0

- Sensortypen je Kategorie bei Einrichtung und in den Hub-Optionen auswählbar; die Auswahl gilt für alle Objekte des jeweiligen Hubs.
- Gemeinsamer Auswahldialog mit Kategorienmenü und abschließendem Speichern; bisherige Auswahl bleibt für unbearbeitete Kategorien erhalten.
- Abgewählte Sensortypen werden einschließlich ihrer Entitäten und unbenutzten Objektgeräte entfernt und bei erneuter Auswahl wieder angelegt.
- Kategorien ohne Sensortypen erzeugen keine API-Anfragen; unbenötigte DNS-, Kundenstatistik- und Traffic-Abfragen sowie Serverabschnitte entfallen.
- Bestehende Hubs behalten ohne individuelle Auswahl alle bisherigen Sensortypen und stabilen Entitätskennungen.

## 0.2.1

- Abgewählte Kategorien werden aus Entitätsregistry und Zustandsanzeige entfernt; unbenutzte Objektgeräte werden ebenfalls gelöscht.
- Bereinigt auch zuvor durch 0.2.0 deaktivierte Kategorien und berücksichtigt nur den jeweiligen Hub.
- Unveränderte Coordinator-Daten lösen keine Zustandsaktualisierung aus; bei Teiländerungen werden nur betroffene Entitäten geschrieben.
- Registrierung, Zustandsänderungen und große Löschvorgänge werden in kleinen Blöcken verarbeitet, um Nachrichtenspitzen zu reduzieren.
- Offene Registrierungen werden beim Entladen abgebrochen, damit ausgeschaltete Kategorien nicht nachträglich wieder erscheinen.

## 0.2.0

- 14 auswählbare Monitoring-Kategorien bei Einrichtung und in den Hub-Optionen.
- Neue Hubs wählen alle Kategorien vor; bestehende Hubs behalten Server und Backups bis zur Änderung.
- Vollständige dokumentierte Monitoringfelder pro Objekt, Kundenstatistiken/-traffic und DNS je Hauptdomain.
- Keine Anfragen für deaktivierte Kategorien, auch nicht zur Key-Prüfung.
- Zugehörige Entitäten werden beim Abwählen deaktiviert und kontrolliert wieder aktiviert.
- GET-Abdeckungsmatrix für alle 43 Pfade; keine redundanten ID-/Namensabfragen oder SSO-Link-Generierung.
- Geheimnisse und nicht dokumentierte Felder werden vor dem Coordinator-Cache verworfen.

## 0.1.4

- HTTP 500 beim Öffnen der Hub-Einstellungen behoben: Intervallfeld verwendet einen serialisierbaren Zahlen-Selector.
- Ganze Minuten von 1–60 werden weiterhin geprüft; Bruchteile erzeugen eine Feldmeldung.
- Regressionstest prüft die tatsächliche Umwandlung des Optionsdialogs für die Oberfläche.

## 0.1.3

- RAM und Festplattenwerte standardmäßig in GB; Festplattenbelegung mit zwei Nachkommastellen.
- Laufzeit als Tage, Stunden und Minuten, mit numerischem Sekundenwert als Attribut.
- Vorhandene Standard-Speichereinheiten werden angepasst, ausdrücklich gewählte Einheiten bleiben erhalten.
- Pro Server auswählbar: Automatisch, nur IPv4 oder nur IPv6; auch bei Einrichtung und erneuter Anmeldung.
- Die Auswahl verhindert IPv4-Verbindungen bei ausschließlich für IPv6 freigegebenen API-Keys.

## 0.1.2

- Backupgeräte werden vorab angelegten Servergeräten über deren Geräte-ID zugeordnet.
- Kein nachträglicher Dictionary-Zugriff auf `DeviceInfo`; Kompatibilität mit älteren Versionen bleibt erhalten.
- Authentifizierungsfehler nennen Domain, Endpunkt und HTTP 401, ohne API-Keys auszugeben.
- Test für HTTP 401 bei einem von zwei Servern: nur dieser Server fordert erneute Anmeldung an, beide Keys bleiben erhalten.
- Zusätzlicher CI-Durchlauf mit Home Assistant 2026.12.2.

## 0.1.1

- Key-Dialoge zeigen die zugehörige Serverdomain und die getrennte Speicherung je Hub.
- API-Keys lassen sich über „Neu konfigurieren“ gezielt pro Server ändern.
- Erneute Authentifizierung bindet die Domain an den ausgewählten Konfigurationseintrag.
- Regressionstests prüfen zwei Server mit eigenen Keys, gleichzeitige Einrichtung,
  API-Anfragen über die gemeinsame HTTP-Session, Neuladen und isolierte Key-Wechsel.

## 0.1.0

- Einrichtung über Domain und API-Key mit passendem Link zur KeyHelp-Verwaltung.
- Serveridentität, Versionen, Laufzeit sowie CPU-, RAM- und Festplattenwerte.
- Backupgeräte je Repository mit Status, laufenden Sicherungen, letztem Erfolg und Problemindikator.
- Einstellbares gemeinsames Abfrageintervall von 1–60 Minuten, Standard 5 Minuten.
- Erneute Authentifizierung, deutsche und englische Texte, HACS-Installation und eigene Logos.
- Lesender Zugriff auf die API-Endpunkte `/server` und `/backups/operations`, basierend auf OpenAPI 2.15.

Automatisierte Tests verwenden synthetische Antworten. Der Betrieb gegen einen echten KeyHelp-Server ist noch nicht verifiziert.
