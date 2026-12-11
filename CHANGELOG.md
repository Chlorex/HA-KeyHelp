# Änderungen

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
