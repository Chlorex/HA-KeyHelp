"""Independent server and backup polling."""

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import AccessDenied, InvalidAuth, KeyHelpClient, KeyHelpError
from .catalog import CONF_CATEGORIES
from .const import CONF_INTERVAL, DEFAULT_INTERVAL
from .models import summarize_backups
from .monitoring import fetch_category, safe_object, server_extra_objects
from .sensor_selection import CONF_SENSOR_TYPES, chosen_sensors, required_server_sections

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
        category: str | None = None,
    ):
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            always_update=False,
            name=f"KeyHelp {client.host} {category or ('backups' if backups else 'server')}",
            update_interval=timedelta(minutes=entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL)),
        )
        self.client = client
        self.backups = backups
        self.category = category or ("backups" if backups else "server")
        self.full = CONF_CATEGORIES in entry.options
        self.repository_ids: set[str] = set()
        self.server_extra = {}
        self.sensor_types = chosen_sensors(entry.options, self.category)
        self.server_sections = (
            required_server_sections(entry.options) if CONF_SENSOR_TYPES in entry.options else None
        )

    async def _async_update_data(self):
        try:
            if self.category == "backups":
                operations = await self.client.backups()
                data = summarize_backups(operations)
                if self.full:
                    from .models import timestamp

                    for repository, values in data.items():
                        jobs = [
                            job for job in operations if str(job.get("id_repository")) == repository
                        ]
                        dated = [
                            (time, job)
                            for job in jobs
                            if (time := timestamp(job.get("started_at")))
                        ]
                        values["latest"] = (
                            safe_object(max(dated, key=lambda pair: pair[0])[1], "backup_operation")
                            if dated
                            else {}
                        )
                        values["operation_count"] = len(jobs)
                self.repository_ids.update(data)
                return data
            if self.category == "server":
                if self.server_sections is not None:
                    data = await self.client.server(sections=self.server_sections)
                else:
                    data = (
                        await self.client.server(full=True)
                        if self.full
                        else await self.client.server()
                    )
                result = safe_object(data, "server")
                self.server_extra = server_extra_objects(result)
                return result
            return await fetch_category(self.client, self.category, sensor_types=self.sensor_types)
        except InvalidAuth as err:
            from .catalog import CATEGORIES

            endpoint = "/api/v2/" + (
                CATEGORIES[self.category][2]
                or ("backups/operations" if self.category == "backups" else "server")
            )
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
