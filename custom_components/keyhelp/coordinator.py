"""Independent server and backup polling."""

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import AccessDenied, InvalidAuth, KeyHelpClient, KeyHelpError
from .const import CONF_INTERVAL, DEFAULT_INTERVAL
from .models import summarize_backups

LOGGER = logging.getLogger(__name__)


class KeyHelpCoordinator(DataUpdateCoordinator):
    """Poll a single endpoint so failures cannot hide unrelated data."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: KeyHelpClient,
        *,
        backups: bool = False,
    ):
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=f"KeyHelp {client.host} {'backups' if backups else 'server'}",
            update_interval=timedelta(minutes=entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL)),
        )
        self.client = client
        self.backups = backups
        self.repository_ids: set[str] = set()

    async def _async_update_data(self):
        try:
            if self.backups:
                data = summarize_backups(await self.client.backups())
                self.repository_ids.update(data)
                return data
            return await self.client.server()
        except InvalidAuth as err:
            endpoint = "/api/v2/backups/operations" if self.backups else "/api/v2/server"
            raise ConfigEntryAuthFailed(
                f"KeyHelp rejected authentication for {self.client.host}{endpoint} (HTTP 401). "
                "Check this server's API key, API permissions and access restrictions."
            ) from err
        except AccessDenied as err:
            raise UpdateFailed(
                "KeyHelp API access denied; check permissions and IP restrictions"
            ) from err
        except KeyHelpError as err:
            raise UpdateFailed("KeyHelp endpoint could not be read") from err
