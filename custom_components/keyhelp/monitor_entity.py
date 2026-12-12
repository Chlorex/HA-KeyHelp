"""Schema-backed monitoring entities discovered per category and object."""

from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorEntityDescription
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .catalog import CATEGORIES, CONF_CATEGORIES
from .const import DOMAIN
from .models import timestamp
from .monitoring import get_path, readings, server_extra_objects
from .sensor_selection import chosen_sensors, selection_key
from .work_queue import ChangedStateMixin

LEGACY_SERVER_PATHS = {
    "meta.hostname",
    "meta.panel_version",
    "meta.api_version",
    "operating_system.label",
    "utilization.load.percent",
    "utilization.memory.percent",
    "utilization.memory.used",
    "utilization.memory.total",
    "utilization.disk_space.percent",
    "utilization.disk_space.used",
    "utilization.disk_space.total",
}


def translation_key(category, path):
    return f"field_{category}_{path.replace('.', '_')}"


class MonitorEntity(ChangedStateMixin, CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, category, identity, path, spec):
        super().__init__(coordinator)
        self.init_changed_state(entry)
        self.category = category
        self.identity = identity
        self.path = path
        self.path_parts = tuple(path.split("."))
        self.spec = spec
        host = entry.data["host"]
        self._attr_unique_id = f"{host}_category_{category}|{identity}|{path}"
        parent = entry.runtime_data.server_device_id
        if category == "server" or identity == "_summary" or category == "ping":
            identifier, name = host, f"KeyHelp {host}"
        elif category == "backups":
            identifier = f"{host}_repository_{identity}"
            name = f"KeyHelp Repository {identity} ({host})"
        else:
            identifier = f"{host}_category_{category}|{identity}"
            obj = (coordinator.data or {}).get(identity, {})
            title = next(
                (
                    obj.get(key)
                    for key in (
                        "domain_utf8",
                        "domain",
                        "email_utf8",
                        "email",
                        "username",
                        "name",
                        "database_name",
                        "ip",
                        "path",
                    )
                    if isinstance(obj.get(key), str) and obj[key]
                ),
                identity,
            )
            name = f"KeyHelp {category.replace('_', ' ')} {title} ({host})"
        link = {}
        if identifier != host:
            link = (
                {"via_device_id": parent}
                if "via_device_id" in DeviceInfo.__annotations__
                else {"via_device": (DOMAIN, host)}
            )
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, identifier)},
            name=name,
            manufacturer="Keyweb",
            model="KeyHelp"
            if identifier == host
            else ("Backup repository" if category == "backups" else CATEGORIES[category][1]),
            **link,
        )

    def raw_value(self):
        if self.identity == "_summary":
            return len(self.coordinator.data or {}) if self.coordinator.data is not None else None
        data = self.coordinator.data or {}
        if self.category == "server":
            if self.identity != "server":
                extras = getattr(self.coordinator, "server_extra", None)
                if extras is None:
                    extras = server_extra_objects(data)
                return get_path(extras.get(self.identity, {}), self.path_parts)
            return get_path(data, self.path_parts)
        return get_path(data.get(self.identity, {}), self.path_parts)

    @property
    def available(self):
        return super().available and self.raw_value() is not None


class MonitorSensor(MonitorEntity, SensorEntity):
    def __init__(self, coordinator, entry, category, identity, path, spec):
        super().__init__(coordinator, entry, category, identity, path, spec)
        unit = spec.get("unit")
        numeric = spec["type"] in ("integer", "number", "array")
        self.entity_description = SensorEntityDescription(
            key=path,
            translation_key=None if spec.get("label") else translation_key(category, path),
            name=spec.get("label"),
            native_unit_of_measurement=unit,
            suggested_unit_of_measurement="GB" if unit == "B" else None,
            suggested_display_precision=2 if unit in ("B", "%") else None,
            device_class=SensorDeviceClass.TIMESTAMP
            if spec.get("timestamp")
            else (SensorDeviceClass.DATA_SIZE if unit == "B" else None),
            state_class=SensorStateClass.MEASUREMENT
            if numeric and not spec.get("timestamp")
            else None,
        )

    @property
    def native_value(self):
        value = self.raw_value()
        if self.spec.get("limit") and value == -1:
            return None
        if self.spec.get("timestamp"):
            return timestamp(value)
        if isinstance(value, list):
            return len(value)
        if isinstance(value, str):
            return value[:255]
        return value

    @property
    def extra_state_attributes(self):
        value = self.raw_value()
        if self.spec.get("limit") and value == -1:
            return {"unlimited": True}
        if isinstance(value, list):
            return {"items": value}
        if isinstance(value, str) and len(value) > 255:
            return {"full_value": value}
        return None


class MonitorBinarySensor(MonitorEntity, BinarySensorEntity):
    def __init__(self, coordinator, entry, category, identity, path, spec):
        super().__init__(coordinator, entry, category, identity, path, spec)
        self.entity_description = BinarySensorEntityDescription(
            key=path, translation_key=translation_key(category, path)
        )

    @property
    def is_on(self):
        value = self.raw_value()
        return value if isinstance(value, bool) else None


def setup_monitor_entities(entry, async_add_entities, *, binary):
    """Discover new objects without rebuilding existing entities on each refresh."""
    if CONF_CATEGORIES not in entry.options:
        return
    for category, coordinator in entry.runtime_data.categories.items():
        known = set()
        selected = chosen_sensors(entry.options, category)

        def discover(category=category, coordinator=coordinator, known=known, selected=selected):
            data = coordinator.data or {}
            objects = {"server": data} if category == "server" else data
            additions = []
            fields = list(readings(category, objects, sensor_types=selected))
            if category not in ("server", "backups", "ping"):
                fields.append(("_summary", "count", {"type": "integer"}))
            for identity, path, spec in fields:
                if selection_key(category, path, identity) not in selected:
                    continue
                if category == "server" and path in LEGACY_SERVER_PATHS:
                    continue
                if (spec["type"] == "boolean") != binary:
                    continue
                key = (identity, path)
                if key not in known:
                    factory = MonitorBinarySensor if binary else MonitorSensor
                    additions.append(factory(coordinator, entry, category, identity, path, spec))
                    known.add(key)
            if additions:
                async_add_entities(additions)

        discover()
        entry.async_on_unload(coordinator.async_add_listener(discover))
