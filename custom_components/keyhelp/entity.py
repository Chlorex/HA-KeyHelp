"""Shared entity identity and device information."""

from homeassistant.const import CONF_HOST
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .work_queue import ChangedStateMixin


class KeyHelpEntity(ChangedStateMixin, CoordinatorEntity):
    """An entity with a stable server/repository identity."""

    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, description, repository=None):
        super().__init__(coordinator)
        self.init_changed_state(entry)
        self.entity_description = description
        self.repository = repository
        host = entry.data[CONF_HOST]
        identifier = host if repository is None else f"{host}_repository_{repository}"
        self._attr_unique_id = f"{identifier}_{description.key}"
        parent = {}
        if repository is not None:
            if "via_device_id" in DeviceInfo.__annotations__:
                parent = {"via_device_id": entry.runtime_data.server_device_id}
            else:
                # Compatibility with HA versions predating via_device_id.
                parent = {"via_device": (DOMAIN, host)}
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, identifier)},
            name=f"KeyHelp {host}"
            if repository is None
            else f"KeyHelp Repository {repository} ({host})",
            manufacturer="Keyweb",
            model="KeyHelp" if repository is None else "Backup repository",
            configuration_url=f"https://{host}/",
            **parent,
        )

    @property
    def available(self):
        return super().available and (
            self.repository is None or self.repository in (self.coordinator.data or {})
        )

    def value(self):
        data = self.coordinator.data or {}
        if self.repository is not None:
            return data.get(self.repository, {}).get(self.entity_description.key)
        if self.entity_description.key == "uptime":
            from .models import uptime_seconds

            return uptime_seconds(data)
        for key in self.entity_description.key.split("."):
            if not isinstance(data, dict):
                return None
            data = data.get(key)
        return data


def add_repository_entities(coordinator, entry, async_add_entities, factory, descriptions):
    """Add repositories discovered later without creating an entity per job."""
    known = set()

    def discover():
        new = coordinator.repository_ids - known
        if new:
            async_add_entities(
                [
                    factory(coordinator, entry, description, repository)
                    for repository in sorted(new)
                    for description in descriptions
                ]
            )
            known.update(new)

    discover()
    entry.async_on_unload(coordinator.async_add_listener(discover))
