"""Monitoring categories and deterministic mapping of entities to categories."""

import json
from pathlib import Path

from .const import DOMAIN

CONF_CATEGORIES = "categories"
CATEGORIES = {
    "server": ("Server-Grunddaten und System", "Server and system", None),
    "ping": ("API-Erreichbarkeit", "API availability", "ping"),
    "admins": ("Administratoren", "Administrators", "admins"),
    "clients": ("Kunden, Statistiken und Traffic", "Clients, statistics and traffic", "clients"),
    "hosting_plans": ("Hostingpläne", "Hosting plans", "hosting-plans"),
    "domains": ("Domains und DNS", "Domains and DNS", "domains"),
    "certificates": ("Zertifikate", "Certificates", "certificates"),
    "emails": ("E-Mail-Postfächer", "Email accounts", "emails"),
    "databases": ("Datenbanken", "Databases", "databases"),
    "ftp_users": ("FTP-Benutzer", "FTP users", "ftp-users"),
    "scheduled_tasks": ("Geplante Aufgaben", "Scheduled tasks", "scheduled-tasks"),
    "directory_protections": (
        "Verzeichnisschutz",
        "Directory protections",
        "directory-protections",
    ),
    "backups": ("Backupvorgänge", "Backup operations", None),
    "fail2ban": ("Fail2Ban", "Fail2Ban", "fail2ban/banned-ips"),
}
LEGACY_CATEGORIES = ["server", "backups"]
FIELDS = json.loads(Path(__file__).with_name("fields.json").read_text(encoding="utf-8"))


def selected_categories(entry):
    """Existing hubs keep their original monitoring until explicitly configured."""
    return set(entry.options.get(CONF_CATEGORIES, LEGACY_CATEGORIES)) & CATEGORIES.keys()


def category_for_unique_id(host, unique_id):
    """Include original sensor IDs to preserve existing dashboards and history."""
    prefix = f"{host}_category_"
    if unique_id.startswith(prefix):
        return unique_id[len(prefix) :].split("|", 1)[0]
    if unique_id.startswith(f"{host}_repository_"):
        return "backups"
    if unique_id.startswith(f"{host}_"):
        return "server"
    return None


def sync_category_entities(hass, entry):
    """Disable deselected entities and restore only category-owned disables."""
    from homeassistant.helpers import entity_registry as er

    selected = selected_categories(entry)
    registry = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        category = category_for_unique_id(entry.data["host"], entity.unique_id)
        if category is None:
            continue
        marker = entity.options.get(DOMAIN, {}).get("category_disabled", False)
        if category not in selected and entity.disabled_by is None:
            registry.async_update_entity_options(
                entity.entity_id, DOMAIN, {"category_disabled": True}
            )
            registry.async_update_entity(
                entity.entity_id, disabled_by=er.RegistryEntryDisabler.INTEGRATION
            )
        elif category in selected and marker:
            registry.async_update_entity_options(entity.entity_id, DOMAIN, {})
            if entity.disabled_by == er.RegistryEntryDisabler.INTEGRATION:
                registry.async_update_entity(entity.entity_id, disabled_by=None)
