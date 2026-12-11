"""Backup problem indicator."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)

from .entity import KeyHelpEntity, add_repository_entities

DESCRIPTIONS = (
    BinarySensorEntityDescription(
        key="problem",
        translation_key="problem",
        device_class=BinarySensorDeviceClass.PROBLEM,
    ),
)


async def async_setup_entry(hass, entry, async_add_entities):
    add_repository_entities(
        entry.runtime_data.backups, entry, async_add_entities, KeyHelpBinarySensor, DESCRIPTIONS
    )


class KeyHelpBinarySensor(KeyHelpEntity, BinarySensorEntity):
    """Whether the latest completed backup was problematic."""

    @property
    def is_on(self):
        return self.value()
