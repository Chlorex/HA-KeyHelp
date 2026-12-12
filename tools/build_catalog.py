"""Build the reviewed monitoring field catalog and GET coverage from OpenAPI."""

import json
import pprint
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SPEC = yaml.safe_load((ROOT / "openapi.yml").read_text(encoding="utf-8"))
SCHEMAS = SPEC["components"]["schemas"]
DENIED = {
    "password",
    "password_hash",
    "password_hash_os",
    "private_key",
    "command",
    "notes",
    "contact_data",
    "extra_directives_immutable",
    "extra_directives_mutable",
    "env_variables",
    "certificate",
    "ca_certificate",
    "csr",
    "messages",
}
MAPPING = {
    "server": "server",
    "ping": "ping",
    "admins": "admin",
    "clients": "client",
    "client_stats": "client-stats",
    "client_traffic": "client-traffic",
    "hosting_plans": "hosting-plan",
    "domains": "domain",
    "dns": "dns",
    "certificates": "certificate",
    "emails": "email",
    "databases": "database",
    "ftp_users": "ftp-user",
    "scheduled_tasks": "scheduled-task",
    "directory_protections": "directory-protection",
    "fail2ban": "fail2ban-banned-ip",
    "backup_operation": "backup-operation",
}


def fields(schema, prefix=""):
    result = {}
    for key, value in schema.get("properties", {}).items():
        if (
            key in DENIED
            or value.get("writeOnly")
            or value.get("deprecated")
            or value.get("format") == "password"
        ):
            continue
        path = prefix + key
        kind = value.get("type")
        if kind == "object":
            result.update(fields(value, path + "."))
            continue
        if kind not in ("string", "integer", "number", "boolean", "array"):
            continue
        item = {"type": kind}
        if value.get("format") == "date-time":
            item["timestamp"] = True
        desc = value.get("description", "").lower()
        if kind in ("integer", "number"):
            if key == "max" or path.startswith(("resource_limits.", "resources.")):
                item["limit"] = True
            if "percent" in desc or key == "percent":
                item["unit"] = "%"
            elif (
                "byte" in desc
                or any(
                    word in path.split(".")
                    for word in ("disk_space", "memory", "swap", "traffic", "consumed_disk_space")
                )
                or (
                    path.startswith(("http.", "ftp.", "pop3.", "imap.", "smtp."))
                    and key in ("in", "out")
                )
                or key in ("size", "max_size", "size_change")
            ):
                item["unit"] = "B"
        if kind == "array":
            properties = value.get("items", {}).get("properties")
            if properties is not None:
                item["properties"] = [k for k in properties if k not in DENIED]
        result[path] = item
    return result


def build():
    catalog = {category: fields(SCHEMAS[schema]) for category, schema in MAPPING.items()}
    catalog["backups"] = {
        f"latest.{key}": value for key, value in catalog["backup_operation"].items()
    }
    catalog["backups"]["operation_count"] = {"type": "integer"}
    (ROOT / "custom_components/keyhelp/fields.json").write_text(
        json.dumps(catalog, indent=2) + "\n", encoding="utf-8"
    )
    (ROOT / "custom_components/keyhelp/fields.py").write_text(
        '"""Generated safe field definitions; regenerate with tools.build_catalog."""\n\nFIELDS = '
        + pprint.pformat(catalog, width=100, sort_dicts=True)
        + "\n",
        encoding="utf-8",
    )
    rows = [
        "# GET-Abdeckung (OpenAPI 2.15)",
        "",
        "Alle Monitoring-Kategorien werden unabhängig ausgewählt. ID-/Namensvarianten liefern dieselben Objekte wie die Listen und werden nicht redundant abgefragt.",
        "",
        "| GET-Pfad | Umsetzung |",
        "| --- | --- |",
    ]
    direct = {
        "/server",
        "/ping",
        "/admins",
        "/clients",
        "/hosting-plans",
        "/domains",
        "/certificates",
        "/emails",
        "/databases",
        "/ftp-users",
        "/scheduled-tasks",
        "/directory-protections",
        "/backups/operations",
        "/fail2ban/banned-ips",
    }
    for path, methods in SPEC["paths"].items():
        if "get" not in methods:
            continue
        if path.startswith("/login/"):
            handling = "Ausgeschlossen: erzeugt einen SSO-Anmeldelink; keine Monitoring-Abfrage."
        elif path in direct:
            handling = "Direkter Abruf, ausschließlich bei aktivierter Kategorie."
        elif path.startswith("/dns/"):
            handling = "DNS je Hauptdomain über ID, zusammen mit Kategorie Domains und DNS."
        elif "/stats" in path or "/traffic" in path:
            handling = (
                "Je Kunde über ID, innerhalb der Kunden-Kategorie. Traffic des aktuellen Monats."
            )
        elif "/resources" in path:
            handling = "Ressourcen werden über die separat ausgewählten Ressourcen-Kategorien gelesen und über id_user zugeordnet; deaktivierte Ressourcen werden nicht zusätzlich geladen."
        else:
            handling = "Gleichwertige Detail-/Namensvariante; Inhalt bereits in der zugehörigen Listenabfrage enthalten."
        rows.append(f"| `{path}` | {handling} |")
    rows += [
        "",
        "Nicht gespeichert/als Sensor veröffentlicht: Passwörter, Passworthashes, private Schlüssel, PEM-Zertifikatsmaterial, freie Notizen/Kontaktdaten, Kommandozeilen, Umgebungsvariablen und zusätzliche PHP-Direktiven. Falls ein Listenendpunkt solche Daten mitsendet, werden sie vor dem Coordinator-Cache verworfen. Die API bietet dafür nicht immer serverseitige Feldfilter.",
        "",
        "Arrays werden je Objekt als Anzahl mit dokumentierten, bereinigten Einträgen als Attribut dargestellt. Lange öffentliche Texte stehen vollständig im Attribut, nicht im begrenzten Zustandsfeld. Nicht dokumentierte Antwortfelder werden verworfen.",
        "",
        "Server umfasst alle sieben /server-Abschnitte. Fehlende Felder werden nicht als 0 interpretiert. Ein einzelner fehlgeschlagener Detailabruf entfernt nur dessen Werte; andere Objekte und Kategorien bleiben nutzbar.",
    ]
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs/get-endpoints.md").write_text("\n".join(rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
