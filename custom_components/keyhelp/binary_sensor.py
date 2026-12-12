"""Backup problem indicator."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)

from .entity import KeyHelpEntity, add_repository_entities
from .sensor_selection import sensor_enabled

DESCRIPTIONS = (
    BinarySensorEntityDescription(
        key="problem",
        translation_key="problem",
        device_class=BinarySensorDeviceClass.PROBLEM,
    ),
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities = entry.runtime_data.work_queue.wrap_add(async_add_entities)
    if entry.runtime_data.backups:
        add_repository_entities(
            entry.runtime_data.backups,
            entry,
            async_add_entities,
            KeyHelpBinarySensor,
            [desc for desc in DESCRIPTIONS if sensor_enabled(entry.options, "backups", desc.key)],
        )
    from .monitor_entity import setup_monitor_entities

    setup_monitor_entities(entry, async_add_entities, binary=True)


class KeyHelpBinarySensor(KeyHelpEntity, BinarySensorEntity):
    """Whether the latest completed backup was problematic."""

    @property
    def is_on(self):
        return self.value()
