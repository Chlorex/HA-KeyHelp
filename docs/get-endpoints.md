# GET-Abdeckung (OpenAPI 2.15)

Alle Monitoring-Kategorien werden unabhängig ausgewählt. ID-/Namensvarianten liefern dieselben Objekte wie die Listen und werden nicht redundant abgefragt.

| GET-Pfad | Umsetzung |
| --- | --- |
| `/server` | Direkter Abruf, ausschließlich bei aktivierter Kategorie. |
| `/ping` | Direkter Abruf, ausschließlich bei aktivierter Kategorie. |
| `/login/{id}` | Ausgeschlossen: erzeugt einen SSO-Anmeldelink; keine Monitoring-Abfrage. |
| `/login/name/{name}` | Ausgeschlossen: erzeugt einen SSO-Anmeldelink; keine Monitoring-Abfrage. |
| `/admins` | Direkter Abruf, ausschließlich bei aktivierter Kategorie. |
| `/admins/{id}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |
| `/admins/name/{name}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |
| `/clients` | Direkter Abruf, ausschließlich bei aktivierter Kategorie. |
| `/clients/{id}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |
| `/clients/{id}/resources` | Ressourcen werden über die separat ausgewählten Ressourcen-Kategorien gelesen und über id_user zugeordnet; deaktivierte Ressourcen werden nicht zusätzlich geladen. |
| `/clients/{id}/stats` | Je Kunde über ID, innerhalb der Kunden-Kategorie. Traffic des aktuellen Monats. |
| `/clients/{id}/traffic` | Je Kunde über ID, innerhalb der Kunden-Kategorie. Traffic des aktuellen Monats. |
| `/clients/name/{name}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |
| `/clients/name/{name}/resources` | Ressourcen werden über die separat ausgewählten Ressourcen-Kategorien gelesen und über id_user zugeordnet; deaktivierte Ressourcen werden nicht zusätzlich geladen. |
| `/clients/name/{name}/stats` | Je Kunde über ID, innerhalb der Kunden-Kategorie. Traffic des aktuellen Monats. |
| `/clients/name/{name}/traffic` | Je Kunde über ID, innerhalb der Kunden-Kategorie. Traffic des aktuellen Monats. |
| `/hosting-plans` | Direkter Abruf, ausschließlich bei aktivierter Kategorie. |
| `/hosting-plans/{id}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |
| `/hosting-plans/name/{name}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |
| `/domains` | Direkter Abruf, ausschließlich bei aktivierter Kategorie. |
| `/domains/{id}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |
| `/domains/name/{name}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |
| `/dns/{id}` | DNS je Hauptdomain über ID, zusammen mit Kategorie Domains und DNS. |
| `/dns/name/{name}` | DNS je Hauptdomain über ID, zusammen mit Kategorie Domains und DNS. |
| `/certificates` | Direkter Abruf, ausschließlich bei aktivierter Kategorie. |
| `/certificates/{id}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |
| `/certificates/name/{name}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |
| `/emails` | Direkter Abruf, ausschließlich bei aktivierter Kategorie. |
| `/emails/{id}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |
| `/emails/name/{name}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |
| `/databases` | Direkter Abruf, ausschließlich bei aktivierter Kategorie. |
| `/databases/{id}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |
| `/databases/name/{name}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |
| `/ftp-users` | Direkter Abruf, ausschließlich bei aktivierter Kategorie. |
| `/ftp-users/{id}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |
| `/ftp-users/name/{name}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |
| `/scheduled-tasks` | Direkter Abruf, ausschließlich bei aktivierter Kategorie. |
| `/scheduled-tasks/{id}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |
| `/directory-protections` | Direkter Abruf, ausschließlich bei aktivierter Kategorie. |
| `/directory-protections/{id}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |
| `/backups/operations` | Direkter Abruf, ausschließlich bei aktivierter Kategorie. |
| `/fail2ban/banned-ips` | Direkter Abruf, ausschließlich bei aktivierter Kategorie. |
| `/fail2ban/banned-ips/{ip}` | Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten. |

Nicht gespeichert/als Sensor veröffentlicht: Passwörter, Passworthashes, private Schlüssel, PEM-Zertifikatsmaterial, freie Notizen/Kontaktdaten, Kommandozeilen, Umgebungsvariablen und zusätzliche PHP-Direktiven. Falls ein Listenendpunkt solche Daten mitsendet, werden sie vor dem Coordinator-Cache verworfen. Die API bietet dafür nicht immer serverseitige Feldfilter.

Arrays werden je Objekt als Anzahl mit dokumentierten, bereinigten Einträgen als Attribut dargestellt. Lange öffentliche Texte stehen vollständig im Attribut, nicht im begrenzten Zustandsfeld. Nicht dokumentierte Antwortfelder werden verworfen.

Server umfasst alle sieben /server-Abschnitte. Fehlende Felder werden nicht als 0 interpretiert. Ein einzelner fehlgeschlagener Detailabruf entfernt nur dessen Werte; andere Objekte und Kategorien bleiben nutzbar.
