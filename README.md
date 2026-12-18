# KeyHelp für Home Assistant

![KeyHelp](https://raw.githubusercontent.com/Chlorex/HA-KeyHelp/main/assets/logo.png)

Überwache deine KeyHelp-Server direkt in Home Assistant: Systemwerte,
Backupstatus und Hosting-Ressourcen stehen als Sensoren und Binärsensoren bereit.
Mehrere Server sind möglich, jeweils mit eigenem API-Key und eigener Auswahl.
Die Integration liest ausschließlich Daten.

## Funktionen

- Serverzustand, CPU-Last, RAM, Festplatte, Laufzeit, Dienste und PHP-Versionen.
- Backups je Repository mit Status, letztem Erfolg und Problemindikator.
- Kunden, Domains und DNS, Zertifikate, Postfächer, Datenbanken und weitere
  Hosting-Ressourcen – insgesamt 14 auswählbare Kategorien.
- Sensortypen je Kategorie für alle Objekte eines Hubs gezielt auswählen.
  Abgewählte Entitäten werden entfernt; unbenötigte Detailabfragen entfallen.

## Installation

Voraussetzungen: **Home Assistant ab 2026.3.0**, ein per HTTPS erreichbarer
KeyHelp-Server und ein API-Key mit passenden Leseberechtigungen.

1. [KeyHelp im Marketplace / HACS öffnen](https://my.home-assistant.io/redirect/hacs_repository/?owner=Chlorex&repository=HA-KeyHelp&category=integration)
   und als Integration installieren. Alternativ das Repository
   `Chlorex/HA-KeyHelp` als benutzerdefiniertes Repository hinzufügen.
2. Nach der Installation Home Assistant neu starten.
3. Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** nach
   **KeyHelp** suchen.

[Manuelle Installation und weitere Details](https://github.com/Chlorex/HA-KeyHelp/blob/main/docs/README.md#installation)

## Einrichtung

1. Die Domain des KeyHelp-Panels eingeben, z. B. `panel.example.com`.
2. Im nächsten Fenster dem erzeugten Link zum Anlegen eines API-Keys folgen:
   `https://panel.example.com/index.php?page=admin_api&action=add`.
   In KeyHelp die API aktivieren, Leserechte erteilen und die ausgehende
   IP-Adresse von Home Assistant freigeben.
3. Den API-Key eintragen und die gewünschten Kategorien auswählen. Bei einer
   Freigabe ausschließlich für IPv6 **Nur IPv6** einstellen.
4. Optional **Einzelne Sensortypen auswählen** aktivieren. Im nächsten Dialog
   Kategorien aufklappen und die Auswahl mit dem Button **Speichern** übernehmen.

Weitere Server über **Hub hinzufügen** mit ihrer eigenen Domain und ihrem
**eigenen API-Key** einrichten.

## Einstellungen und Alltag

Über das **Einstellungsrädchen des Hubs** lassen sich Kategorien, Sensortypen,
IP-Version und Abfrageintervall ändern. Standard: **5 Minuten**, einstellbar
von **1 bis 60 ganzen Minuten**.

Je Kategorie bietet die **Schnellauswahl** „Alle auswählen“, „Alle abwählen“
oder „Einzelauswahl verwenden“. **Speichern** übernimmt die Änderungen direkt.
Kategorien ohne ausgewählte Sensortypen werden nicht abgefragt. Entfernte
Entitäten gegebenenfalls aus Dashboards und Automationen nehmen.

RAM und Festplattenwerte erscheinen standardmäßig in **GB**, die
Festplattenbelegung mit **zwei Nachkommastellen** und die Laufzeit in
**Tagen, Stunden und Minuten**.

## Kurzer Changelog

- **0.3.2.1:** Aufklappbare Kategorien und direkter „Speichern“-Button im selben Fenster.
- **0.3.1:** „Alle auswählen“ und „Alle abwählen“ je Kategorie.
- **0.3.0:** Sensortypen pro Hub und Kategorie auswählen; abgewählte Entitäten entfernen.

[Vollständiger Changelog](https://github.com/Chlorex/HA-KeyHelp/blob/main/CHANGELOG.md)

## Dokumentation und Hilfe

- [Vollständige Dokumentation](https://github.com/Chlorex/HA-KeyHelp/blob/main/docs/README.md)
- [Fehlerbehebung und IP-Freigaben](https://github.com/Chlorex/HA-KeyHelp/blob/main/docs/README.md#fehlerbehebung)
- [Problem melden](https://github.com/Chlorex/HA-KeyHelp/issues)

Unabhängige Community-Integration; kein offizielles Produkt der Keyweb AG.
[MIT-Lizenz](https://github.com/Chlorex/HA-KeyHelp/blob/main/LICENSE).
