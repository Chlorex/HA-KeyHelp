"""KeyHelp read-only integration."""

import asyncio
from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_KEY, CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import KeyHelpClient
from .catalog import categories_to_poll, sync_category_entities
from .const import CONF_IP_VERSION, DEFAULT_IP_VERSION, DOMAIN, IP_FAMILIES, PLATFORMS
from .coordinator import KeyHelpCoordinator
from .work_queue import EntityWorkQueue


@dataclass
class KeyHelpData:
    """Shared runtime state."""

    server: KeyHelpCoordinator | None
    backups: KeyHelpCoordinator | None
    server_device_id: str
    categories: dict[str, KeyHelpCoordinator]
    work_queue: EntityWorkQueue


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up both coordinators, including when one endpoint is unavailable."""
    await sync_category_entities(hass, entry)
    client = KeyHelpClient(
        async_get_clientsession(
            hass, family=IP_FAMILIES[entry.options.get(CONF_IP_VERSION, DEFAULT_IP_VERSION)]
        ),
        entry.data[CONF_HOST],
        entry.data[CONF_API_KEY],
    )
    selected = categories_to_poll(entry.options)
    coordinators = {
        category: KeyHelpCoordinator(hass, entry, client, category=category)
        for category in sorted(selected)
    }
    server = coordinators.get("server")
    backups = coordinators.get("backups")
    # Config flow validates access. Runtime outages remain isolated per endpoint.
    await asyncio.gather(*(coordinator.async_refresh() for coordinator in coordinators.values()))
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.data[CONF_HOST])},
        name=f"KeyHelp {entry.data[CONF_HOST]}",
        manufacturer="Keyweb",
        model="KeyHelp",
        configuration_url=f"https://{entry.data[CONF_HOST]}/",
    )
    queue = EntityWorkQueue(hass)
    entry.runtime_data = KeyHelpData(server, backups, device.id, coordinators, queue)
    entry.async_on_unload(queue.cancel)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if queue := getattr(entry.runtime_data, "work_queue", None):
        queue.cancel()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
