"""Server metrics and compact backup summaries."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfInformation
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN
from .entity import KeyHelpEntity, add_repository_entities
from .sensor_selection import sensor_enabled


def description(
    key,
    *,
    unit=None,
    device_class=None,
    measurement=False,
    diagnostic=False,
    display_unit=None,
    precision=None,
):
    return SensorEntityDescription(
        key=key,
        translation_key=key.replace(".", "_"),
        native_unit_of_measurement=unit,
        device_class=device_class,
        state_class=SensorStateClass.MEASUREMENT if measurement else None,
        entity_category=EntityCategory.DIAGNOSTIC if diagnostic else None,
        suggested_unit_of_measurement=display_unit,
        suggested_display_precision=precision,
    )


SERVER_SENSORS = (
    description("meta.hostname", diagnostic=True),
    description("meta.panel_version", diagnostic=True),
    description("meta.api_version", diagnostic=True),
    description("operating_system.label", diagnostic=True),
    description("uptime"),
    description("utilization.load.percent", unit=PERCENTAGE, measurement=True),
    description("utilization.memory.percent", unit=PERCENTAGE, measurement=True),
    description(
        "utilization.memory.used",
        unit=UnitOfInformation.BYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        measurement=True,
        display_unit=UnitOfInformation.GIGABYTES,
        precision=2,
    ),
    description(
        "utilization.memory.total",
        unit=UnitOfInformation.BYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        diagnostic=True,
        display_unit=UnitOfInformation.GIGABYTES,
        precision=2,
    ),
    description("utilization.disk_space.percent", unit=PERCENTAGE, measurement=True, precision=2),
    description(
        "utilization.disk_space.used",
        unit=UnitOfInformation.BYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        measurement=True,
        display_unit=UnitOfInformation.GIGABYTES,
        precision=2,
    ),
    description(
        "utilization.disk_space.total",
        unit=UnitOfInformation.BYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        diagnostic=True,
        display_unit=UnitOfInformation.GIGABYTES,
        precision=2,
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
    async_add_entities = data.work_queue.wrap_add(async_add_entities)
    # HA remembers suggested units from older releases. Update defaults only;
    # preserve units explicitly chosen by the user in the entity settings.
    registry = er.async_get(hass)
    for desc in SERVER_SENSORS:
        if desc.suggested_unit_of_measurement is None:
            continue
        entity_id = registry.async_get_entity_id(
            "sensor", DOMAIN, f"{entry.data['host']}_{desc.key}"
        )
        if entity_id is None:
            continue
        registered = registry.async_get(entity_id)
        if registered and "unit_of_measurement" not in registered.options.get("sensor", {}):
            registry.async_update_entity_options(
                entity_id,
                "sensor.private",
                {
                    **registered.options.get("sensor.private", {}),
                    "suggested_unit_of_measurement": desc.suggested_unit_of_measurement,
                },
            )
    if data.server:
        async_add_entities(
            [
                KeyHelpSensor(data.server, entry, desc)
                for desc in SERVER_SENSORS
                if sensor_enabled(entry.options, "server", desc.key)
            ]
        )
    if data.backups:
        add_repository_entities(
            data.backups,
            entry,
            async_add_entities,
            KeyHelpSensor,
            [desc for desc in BACKUP_SENSORS if sensor_enabled(entry.options, "backups", desc.key)],
        )
    from .monitor_entity import setup_monitor_entities

    setup_monitor_entities(entry, async_add_entities, binary=False)


class KeyHelpSensor(KeyHelpEntity, SensorEntity):
    """A metric from a shared coordinator."""

    @property
    def native_value(self):
        value = self.value()
        if self.entity_description.key == "uptime" and value is not None:
            days, remainder = divmod(value, 86400)
            hours, remainder = divmod(remainder, 3600)
            return f"{days} d {hours} h {remainder // 60} min"
        return value

    @property
    def extra_state_attributes(self):
        if self.entity_description.key == "uptime":
            return {"uptime_seconds": self.value()}
        return None
