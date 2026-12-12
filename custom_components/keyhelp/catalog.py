"""Monitoring categories and deterministic mapping of entities to categories."""

import asyncio

from . import work_queue
from .const import DOMAIN
from .fields import FIELDS  # noqa: F401
from .sensor_selection import chosen_sensors, field_for_unique_id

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


def selected_categories(entry):
    """Existing hubs keep their original monitoring until explicitly configured."""
    return set(entry.options.get(CONF_CATEGORIES, LEGACY_CATEGORIES)) & CATEGORIES.keys()


def categories_to_poll(options):
    return {
        category
        for category in options.get(CONF_CATEGORIES, LEGACY_CATEGORIES)
        if category in CATEGORIES and chosen_sensors(options, category)
    }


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


async def sync_category_entities(hass, entry):
    """Remove deselected categories, including entries disabled by older versions."""
    from homeassistant.helpers import device_registry as dr
    from homeassistant.helpers import entity_registry as er

    selected = selected_categories(entry)
    sensor_types = {category: chosen_sensors(entry.options, category) for category in selected}
    registry = er.async_get(hass)
    mutations = 0
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        category = category_for_unique_id(entry.data["host"], entity.unique_id)
        if category is None:
            continue
        marker = entity.options.get(DOMAIN, {}).get("category_disabled", False)
        if marker:
            # Clear the old integration-owned disable before HA stores the deleted
            # entry, so selecting the category again can restore it normally.
            registry.async_update_entity_options(entity.entity_id, DOMAIN, {})
            if entity.disabled_by == er.RegistryEntryDisabler.INTEGRATION:
                registry.async_update_entity(entity.entity_id, disabled_by=None)
        field = field_for_unique_id(entry.data["host"], entity.unique_id)
        if category not in selected or (field and field[1] not in sensor_types[category]):
            registry.async_remove(entity.entity_id)
            hass.states.async_remove(entity.entity_id)
            mutations += 1
            if mutations % work_queue.BATCH_SIZE == 0:
                await asyncio.sleep(work_queue.BATCH_DELAY)
    devices = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
        identifiers = [identifier for domain, identifier in device.identifiers if domain == DOMAIN]
        if not any(
            identifier != entry.data["host"]
            and category_for_unique_id(entry.data["host"], identifier) in CATEGORIES
            for identifier in identifiers
        ):
            continue
        if hasattr(device, "config_entry_id"):
            owned = device.config_entry_id == entry.entry_id
        else:
            owned = device.config_entries == {entry.entry_id}
        if owned and not er.async_entries_for_device(
            registry, device.id, include_disabled_entities=True
        ):
            devices.async_remove_device(device.id)
            mutations += 1
            if mutations % work_queue.BATCH_SIZE == 0:
                await asyncio.sleep(work_queue.BATCH_DELAY)
