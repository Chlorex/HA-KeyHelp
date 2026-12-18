# KeyHelp für Home Assistant

## Neu in 0.3.2: Speichern über einen echten Button

Das Kategorienmenü führt über **Auswahl prüfen** zu einer Zusammenfassung.
Der Button **Auswahl speichern** am unteren Rand dieses Dialogs übernimmt die
Änderungen. Vorher bleibt die Auswahl ein Entwurf.

## Neu in 0.3.1: Schnellauswahl

In jedem Kategoriedialog bietet **Schnellauswahl** die Aktionen **Alle auswählen**
und **Alle abwählen**. Aktion wählen und absenden: Die aktualisierte Liste wird
angezeigt und lässt sich anschließend noch einzeln anpassen. Mit der
Schnellauswahl **Auswahl übernehmen** und erneutem Absenden geht es zurück zur
Kategorienübersicht. Über **Auswahl prüfen** gelangst du zur Zusammenfassung. Erst der dortige Button
**Auswahl speichern** übernimmt die Änderungen für den Hub.

## Neu in 0.3.0: Sensortypen pro Kategorie auswählen

Im API-Key-Dialog oder unter dem **Einstellungsrädchen des Hubs** die Option
**Einzelne Sensortypen auswählen** aktivieren und absenden. Anschließend eine
Kategorie öffnen, die gewünschten Sensortypen markieren und zurück zur
Kategorienübersicht wechseln. Weitere Kategorien bearbeiten und mit
**Auswahl prüfen** zur Zusammenfassung wechseln. Dort mit dem Button
**Auswahl speichern** abschließen. Erst dann werden die Änderungen übernommen.

Die Auswahl gilt je Kategorie für **alle Objekte dieses Hubs**: Beispielsweise
legt „Größe“ für jedes Postfach einen Sensor an. Auch Binärsensoren,
Objektanzahlen, einzelne Portwerte und PHP-Versionen lassen sich auswählen.
Unbearbeitete Kategorien behalten ihre bisherige Auswahl; standardmäßig bleiben
alle Sensortypen ausgewählt. Die Einstellungen anderer Hubs bleiben unabhängig.

Abgewählte Sensortypen werden einschließlich aller zugehörigen Entitäten aus der
Entitätsregistry entfernt. Unbenutzte Objektgeräte werden ebenfalls entfernt.
Beim erneuten Auswählen entstehen die Entitäten anhand der API-Daten wieder.
Automationen und Dashboards, die entfernte Entitäten verwenden, entsprechend anpassen.

Ohne ausgewählte Sensortypen wird die Kategorie überhaupt nicht abgefragt.
Kundenstatistiken, Kundentraffic und DNS entfallen jeweils, wenn daraus kein
Sensortyp benötigt wird. Beim Server werden nur benötigte Abschnitte angefordert.
Andere Listenendpunkte liefern weiterhin ihre vollständige Antwort, da die API
keinen Filter für einzelne Felder anbietet; daraus entstehen nur gewählte Entitäten.

## Neu in 0.2.0: Kategorien und vollständiges Monitoring

Beim Einrichten werden im API-Key-Dialog die gewünschten Kategorien ausgewählt.
Bei neuen Hubs sind alle Monitoring-Kategorien vorausgewählt. Bestehende Hubs
behalten zunächst Server und Backups; die Auswahl lässt sich über das
Einstellungsrädchen pro Hub ändern. Auch eine leere Auswahl ist möglich und
verursacht keine API-Anfragen, einschließlich der Key-Prüfung.

| Kategorie | Daten |
| --- | --- |
| Server-Grunddaten und System | Alle sieben `/server`-Abschnitte: Metadaten, Betriebssystem, Last, Ressourcen, Komponenten, PHP-Interpreter, Ports |
| API-Erreichbarkeit | `/ping` |
| Administratoren | Konten und Metadaten ohne Zugangsdaten |
| Kunden | Konten, Limits, Berechtigungen, Statistiken und Traffic des aktuellen Monats |
| Hostingpläne | Ressourcenlimits und Berechtigungen |
| Domains und DNS | Domains, Sicherheitseinstellungen, DNS-Zonen und Records je Hauptdomain |
| Zertifikate | Namen, Ablaufzeiten, Aussteller, gesicherte Domains und Nutzung |
| E-Mail-Postfächer | Größe, Limits, Status, Aliasse, Weiterleitungen und Schutzoptionen |
| Datenbanken | Größe, Namen, Benutzer und freigegebene Hosts |
| FTP-Benutzer | Status und dokumentierte Kontometadaten |
| Geplante Aufgaben | Status, Typ und Zeitplan; keine Kommandozeilen |
| Verzeichnisschutz | Status und Konfiguration ohne Passwort/Hash |
| Backupvorgänge | Bisherige Sicherungssensoren je Repository plus Anzahl und neuester Vorgang aller Typen |
| Fail2Ban | Gesperrte IP-Adressen und Jails |

Pro Objekt entstehen Sensoren für dokumentierte Werte und Binärsensoren für
Boolesche Zustände. Arrays erscheinen als Anzahl mit bereinigten Einträgen im
Attribut `items`. Übersichten enthalten zusätzlich die Anzahl der Objekte.
Neue Objekte werden während des Betriebs erkannt. Verschwundene Objekte oder
fehlende Felder werden unverfügbar, statt alte Werte als aktuell auszugeben.
Unbegrenzte Ressourcenlimits (`-1`) erhalten das Attribut `unlimited: true`;
der numerische Zustand bleibt dabei unbekannt, statt einen negativen GB-Wert zu zeigen.

Nur aktivierte Kategorien werden geprüft und regelmäßig geladen. Die Kategorie
Kunden umfasst `/clients` sowie Statistiken und Traffic je Kunde. Domains und DNS
umfasst `/domains` und DNS je Hauptdomain. Andere Ressourcen werden nicht heimlich
als Kunden-Unterabfrage nachgeladen. Je ID/Name gleichwertige Detail-Endpunkte
werden nicht zusätzlich zur vollständigen Listenabfrage aufgerufen.

Ab Version 0.2.1 werden beim Abwählen einer Kategorie deren Entitäten aus der
Entitätsregistry entfernt, einschließlich bereits in 0.2.0 deaktivierter Einträge.
Nicht mehr benötigte Objektgeräte werden ebenfalls entfernt. Der Hub bleibt
eingerichtet. Beim erneuten Auswählen werden die Entitäten anhand der API-Daten
neu bereitgestellt. Konfigurationsänderungen laden den Hub neu.

Große Mengen neuer oder entfernter Entitäten werden schrittweise verarbeitet,
damit die Oberfläche Zeit hat, die Änderungen zu übernehmen. Regelmäßige Abrufe
schreiben nur tatsächlich geänderte Werte und Erreichbarkeitszustände. Bei großen
Kategorien kann das vollständige Anlegen oder Entfernen deshalb etwas dauern.

Login-Links, Passwörter, Passworthashes und private Schlüssel sind ausgeschlossen.
Sendet ein Listenendpunkt sensible Felder mit, werden diese vor dem Speichern im
Coordinator verworfen. Auch freie Notizen/Kontaktdaten, Kommandozeilen und
zusätzliche Direktiven werden nicht als Monitoringdaten gespeichert.

Die [Abdeckung aller 43 GET-Pfade](docs/get-endpoints.md) erläutert direkte Abrufe,
gleichwertige Varianten und bewusst ausgeschlossene Login-Endpunkte. Grundlage
bleibt die lokale OpenAPI-Spezifikation 2.15. Je nach Anzahl von Objekten können
sehr viele Sensoren entstehen; für große Server empfiehlt sich eine gezielte
Kategorienauswahl. Der API-Key benötigt Leseberechtigungen für die Auswahl.

![KeyHelp](assets/logo.png)

Serverdaten und Backupstatus deines KeyHelp-Servers direkt in Home Assistant.
Die Integration liest ausschließlich Daten und löst keine Aktionen auf dem Server aus.

## Installation

Voraussetzung: Home Assistant ab **2026.3.0**, ein per HTTPS erreichbarer KeyHelp-Server
und ein API-Key mit Leseberechtigung für die ausgewählten Monitoring-Kategorien.

### HACS

1. In HACS die **benutzerdefinierten Repositorys** öffnen.
2. `https://github.com/Chlorex/HA-KeyHelp` mit Typ **Integration** hinzufügen.
3. **KeyHelp** herunterladen und Home Assistant neu starten.
4. Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** nach **KeyHelp** suchen.

Die Aufnahme in den allgemeinen HACS-Katalog ist damit nicht verbunden.

Ab Home Assistant 2026.11 erfolgt die Installation über **Einstellungen → Marketplace**.
Der folgende Link fügt das Repository bei Bedarf als benutzerdefiniertes Repository
hinzu und funktioniert auch mit älteren HACS-Installationen:

[KeyHelp im Marketplace / HACS öffnen](https://my.home-assistant.io/redirect/hacs_repository/?owner=Chlorex&repository=HA-KeyHelp&category=integration)

### Manuell

`keyhelp.zip` aus dem Release herunterladen und nach
`<config>/custom_components/keyhelp/` entpacken. Dort muss direkt die `manifest.json`
liegen. Alternativ diesen Ordner aus dem Repository kopieren. Home Assistant neu
starten und die Integration wie oben hinzufügen.

## Einrichtung und API-Key

1. Die Domain des KeyHelp-Panels eingeben, z. B. `panel.example.com`.
   `https://panel.example.com` und abweichende HTTPS-Ports werden ebenfalls akzeptiert.
2. Im nächsten Fenster dem automatisch erzeugten Link folgen:
   `https://panel.example.com/index.php?page=admin_api&action=add`.
3. In KeyHelp als Administrator die API unter **Konfiguration → API** aktivieren
   und einen API-Key anlegen. Lesenden Zugriff auf die ausgewählten Kategorien
   erlauben; für Server und Backups sind dies `/server` und `/backups/operations`.
   Die ausgehende IP-Adresse von Home Assistant
   freigeben; bei NAT ist dies normalerweise die öffentliche IP des Anschlusses.
4. Den API-Key im Einrichtungsdialog eintragen und die Kategorien auswählen.
   Nur deren Hauptendpunkte werden vor dem Speichern geprüft; die Detailabfragen
   je Kunde und Domain folgen im regulären Abruf. Bei leerer Auswahl entfällt die
   API-Prüfung. Der Key wird als vertrauliche Zugangsinformation in der
   Home-Assistant-Konfiguration gespeichert und nicht in Logs ausgegeben.

Jede Domain kann einmal eingerichtet werden; mehrere Server sind möglich.
Für jeden weiteren Server auf der KeyHelp-Integrationsseite **Hub hinzufügen** wählen
und dessen eigene Domain sowie dessen eigenen API-Key eintragen. Jeder Hub ist ein
separater Konfigurationseintrag mit eigenen Zugangsdaten. Die Backupgeräte eines
Servers verwenden den Key ihres übergeordneten Server-Hubs.
Zum Ändern eines vorhandenen Keys im Menü des betreffenden Servereintrags
**Neu konfigurieren** wählen. Der Dialog nennt die zugehörige Domain und ändert
ausschließlich diesen Server. Bereits versehentlich ersetzte Keys dort erneut eintragen;
der ursprüngliche Key lässt sich nicht automatisch wiederherstellen.
Bei einem ungültig gewordenen Key fordert Home Assistant zur erneuten Anmeldung auf.
Bei einem Domainwechsel die Integration entfernen und unter der neuen Domain hinzufügen.

## Daten und Aktualisierung

Unter **Konfigurieren** lässt sich das gemeinsame Abfrageintervall für Server und
Backups auf **1 bis 60 ganze Minuten** einstellen. Standard: **5 Minuten**.
Einzelne ausgefallene Endpunkte machen nur ihre zugehörigen Sensoren unverfügbar.
Nach vorübergehenden Fehlern wird beim nächsten Intervall erneut abgefragt.

| Gerät | Sensoren |
| --- | --- |
| Server | Hostname, KeyHelp-Version, API-Version, Betriebssystem, Laufzeit |
| Server | CPU-Last in Prozent, RAM-Belegung in Prozent/Bytes, RAM gesamt |
| Server | Festplattenbelegung in Prozent/Bytes, Festplatte gesamt |
| Je Backup-Repository | Laufende Sicherungen, Zustand und Start der neuesten Sicherung, letzter erfolgreicher Abschluss, Problemindikator |

Die CPU-Anzeige ist die KeyHelp-Last der letzten Minute relativ zur Kernzahl,
keine direkt gemessene CPU-Auslastung. Festplattenwerte betreffen das primäre Dateisystem.
Zeitpunkte werden von Home Assistant in der eingestellten Zeitzone angezeigt.

Speicherwerte für RAM und Festplatten werden standardmäßig in **GB** angezeigt
(1 GB = 1.000.000.000 Bytes), mit zwei Nachkommastellen. Die prozentuale
Festplattenbelegung verwendet ebenfalls zwei Nachkommastellen in der Anzeige;
intern bleiben die Messwerte ungerundet. Bereits selbst gewählte Anzeigeeinheiten
bleiben erhalten. Die Laufzeit erscheint als **Tage, Stunden, Minuten**, z. B.
`12 d 3 h 45 min`; der numerische Sekundenwert bleibt im Attribut `uptime_seconds`
für Automationen verfügbar.

### IP-Freigaben und IPv4/IPv6

Bei der Einrichtung, erneuten Anmeldung und unter **Konfigurieren** kann jeder
Server auf **Automatisch**, **Nur IPv4** oder **Nur IPv6** eingestellt werden.
Standard bleibt Automatisch. Ist ein API-Key ausschließlich für die ausgehende
IPv6-Adresse von Home Assistant freigegeben, **Nur IPv6** auswählen. Das gilt
auch für die Prüfung des Keys während der Einrichtung. Die Domain bleibt für
HTTPS und Zertifikatsprüfung erhalten; es wird kein unverschlüsselter IP-Aufruf
verwendet. Ohne funktionierende IPv6-Verbindung scheitert die Verbindung bei
dieser Auswahl, anstatt auf IPv4 auszuweichen.

KeyHelp kann auch eine nicht freigegebene Quell-IP mit **HTTP 401** beantworten.
Die Freigabe muss zur tatsächlich vom Server gesehenen ausgehenden Adresse von
Home Assistant passen, einschließlich möglicher wechselnder IPv6-Adressen.

Backupgeräte werden anhand der Repository-ID aus allen gelieferten Vorgängen
automatisch angelegt, auch wenn sie erst später auftauchen. Nur Vorgänge vom Typ
`backup` fließen in die Sicherungssensoren ein. Namen von Repositorys werden durch
diese Endpunkte nicht geliefert.

`pending`, `preparing`, `processing` und `ending` zählen als laufend.
`finished` ist erfolgreich; `finished_unclean` und `canceled` setzen den
Problemindikator für die neueste abgeschlossene Sicherung. Ein späterer erfolgreicher
Abschluss setzt ihn zurück. Unbekannte Zustände werden als Rohwert angezeigt und
nicht als Erfolg gewertet. Ohne passende Zeitstempel bleibt die Auswahl unbekannt.

Die API liefert nur Vorgänge der **letzten 180 Tage**. Fehlende Einträge bedeuten
nicht, dass noch nie gesichert wurde. Ohne Sicherungshistorie bleiben Zeitpunkte,
Status und Problemindikator unbekannt. Verschwindet ein Repository aus der
API-Historie, bleiben seine vorhandenen Entitäten erhalten, werden aber unverfügbar.
Nach einem Neustart ohne Historie lassen sich solche Geräte über Home Assistant
entfernen. Es werden keine vollständigen Listen oder sensiblen Backupmeldungen als
Entitätsattribute gespeichert.

## Fehlerbehebung

- **API-Key ungültig (401):** Key prüfen oder erneute Anmeldung durchführen.
- **Zugriff verweigert (403):** API-Aktivierung, Endpunktberechtigungen und IP-Freigabe in KeyHelp prüfen.
- **Zertifikatsfehler:** Ein gültiges, zur Paneldomain passendes TLS-Zertifikat installieren. Die Zertifikatsprüfung ist immer aktiv.
- **Verbindungsfehler:** Erreichbarkeit von Home Assistant aus, DNS, Firewall und HTTPS-Port prüfen. Weiterleitungen auf andere URLs werden nicht verfolgt.
- **500/503:** KeyHelp kann während eines Webserver-Reloads kurzzeitig nicht antworten; der nächste planmäßige Abruf versucht es erneut.

## Entwicklung und Prüfumfang

Grundlage ist die unverändert mitgelieferte **OpenAPI 2.15** in `openapi.yml`.
Die im Projektauftrag verlinkte Version 2.16 ist noch nicht gesondert geprüft.
API-Basis: `https://<domain>/api/v2`, Header: `X-API-Key`.

```sh
python -m pip install -r requirements-test.txt
ruff check .
pytest --cov=custom_components.keyhelp
```

Die CI prüft die Integration zusätzlich mit hassfest und der HACS-Validierung.
Der Feldkatalog wird aus der Spezifikation erzeugt mit `python -m tools.build_catalog`;
anschließend `ruff format custom_components/keyhelp/fields.py` ausführen.
Die automatischen Tests verwenden nachgebildete API-Antworten. Ein Livebetrieb
gegen einen echten KeyHelp-Server ist bisher **nicht verifiziert**.

Zum Entfernen: Integration unter **Geräte & Dienste** löschen, danach bei Bedarf
über HACS deinstallieren beziehungsweise den Ordner entfernen und Home Assistant neu starten.
Den nicht mehr benötigten API-Key anschließend in KeyHelp widerrufen.

## Aufnahme in den Marketplace-Katalog

Marketplace und HACS verwenden denselben Katalog in
[`hacs/default`](https://github.com/hacs/default). Ein GitHub-Release allein
nimmt die Integration noch nicht in die allgemeine Suche auf. Bis zur Aufnahme
können Nutzer den Installationslink oben verwenden.

Für die Einreichung durch den Repository-Inhaber:

1. HACS-Validierung und Hassfest ohne ausgeschlossene Prüfungen erfolgreich
   ausführen und danach einen vollständigen GitHub-Release veröffentlichen.
2. `hacs/default` im persönlichen GitHub-Konto forken und einen neuen Branch
   von `master` erstellen.
3. In der JSON-Liste `integration` den Eintrag `Chlorex/HA-KeyHelp` alphabetisch
   einsortieren; Groß-/Kleinschreibung genau beibehalten.
4. Einen Pull Request an `hacs/default` erstellen, Bearbeitung durch Maintainer
   erlauben und das PR-Template vollständig ausfüllen. Den aktuellen Release
   sowie erfolgreiche HACS- und Hassfest-Läufe verlinken.

README, `hacs.json`, Integrationsmanifest, englische Übersetzungen und lokale
Brand-Bilder liegen im Repository. Beschreibung, Topics und aktivierte Issues
sind ebenfalls erforderlich. Die Aufnahme erfolgt nach Prüfung durch das
Katalog-Team; anschließend erscheint das Repository beim nächsten Katalogscan.

Maßgeblich ist die aktuelle Anleitung
[Get into the catalog](https://contributors.home-assistant.io/marketplace/guides/catalog/).

## Lizenz und Marken

Neuer Integrationscode: [MIT](LICENSE). `openapi.yml` stammt aus der KeyHelp-API-
Dokumentation und wird nicht durch diese MIT-Lizenz neu lizenziert; enthaltene
Urheber- und Lizenzhinweise bleiben maßgeblich.

KeyHelp ist eine Marke der Keyweb AG. Dies ist eine unabhängige Community-Integration.
Das Projektlogo wurde mit KI erstellt, orientiert sich am Zahnradmotiv von KeyHelp
und verwendet #00DBE7 und #39E74E. Es ist kein offizielles KeyHelp- oder Home-Assistant-Logo.
