"""KeyHelp read-only integration."""

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_KEY, CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import KeyHelpClient
from .const import CONF_IP_VERSION, DEFAULT_IP_VERSION, DOMAIN, IP_FAMILIES, PLATFORMS
from .coordinator import KeyHelpCoordinator


@dataclass
class KeyHelpData:
    """Shared runtime state."""

    server: KeyHelpCoordinator
    backups: KeyHelpCoordinator
    server_device_id: str


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up both coordinators, including when one endpoint is unavailable."""
    client = KeyHelpClient(
        async_get_clientsession(
            hass, family=IP_FAMILIES[entry.options.get(CONF_IP_VERSION, DEFAULT_IP_VERSION)]
        ),
        entry.data[CONF_HOST],
        entry.data[CONF_API_KEY],
    )
    server = KeyHelpCoordinator(hass, entry, client)
    backups = KeyHelpCoordinator(hass, entry, client, backups=True)
    # Config flow validates access. Runtime outages remain isolated per endpoint.
    await server.async_refresh()
    await backups.async_refresh()
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.data[CONF_HOST])},
        name=f"KeyHelp {entry.data[CONF_HOST]}",
        manufacturer="Keyweb",
        model="KeyHelp",
        configuration_url=f"https://{entry.data[CONF_HOST]}/",
    )
    entry.runtime_data = KeyHelpData(server, backups, device.id)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
