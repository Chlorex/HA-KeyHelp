"""Server metrics and compact backup summaries."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfInformation, UnitOfTime

from .entity import KeyHelpEntity, add_repository_entities


def description(key, *, unit=None, device_class=None, measurement=False, diagnostic=False):
    return SensorEntityDescription(
        key=key,
        translation_key=key.replace(".", "_"),
        native_unit_of_measurement=unit,
        device_class=device_class,
        state_class=SensorStateClass.MEASUREMENT if measurement else None,
        entity_category=EntityCategory.DIAGNOSTIC if diagnostic else None,
    )


SERVER_SENSORS = (
    description("meta.hostname", diagnostic=True),
    description("meta.panel_version", diagnostic=True),
    description("meta.api_version", diagnostic=True),
    description("operating_system.label", diagnostic=True),
    description("uptime", unit=UnitOfTime.SECONDS, device_class=SensorDeviceClass.DURATION),
    description("utilization.load.percent", unit=PERCENTAGE, measurement=True),
    description("utilization.memory.percent", unit=PERCENTAGE, measurement=True),
    description(
        "utilization.memory.used",
        unit=UnitOfInformation.BYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        measurement=True,
    ),
    description(
        "utilization.memory.total",
        unit=UnitOfInformation.BYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        diagnostic=True,
    ),
    description("utilization.disk_space.percent", unit=PERCENTAGE, measurement=True),
    description(
        "utilization.disk_space.used",
        unit=UnitOfInformation.BYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        measurement=True,
    ),
    description(
        "utilization.disk_space.total",
        unit=UnitOfInformation.BYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        diagnostic=True,
    ),
)
BACKUP_SENSORS = (
    description("running", measurement=True),
    description("state"),
    description("started_at", device_class=SensorDeviceClass.TIMESTAMP),
    description("last_success", device_class=SensorDeviceClass.TIMESTAMP),
)


async def async_setup_entry(hass, entry, async_add_entities):
    data = entry.runtime_data
    async_add_entities([KeyHelpSensor(data.server, entry, desc) for desc in SERVER_SENSORS])
    add_repository_entities(data.backups, entry, async_add_entities, KeyHelpSensor, BACKUP_SENSORS)


class KeyHelpSensor(KeyHelpEntity, SensorEntity):
    """A metric from a shared coordinator."""

    @property
    def native_value(self):
        return self.value()
