"""Stable per-category sensor type selection, independent of object discovery."""

from functools import cache

from .fields import FIELDS

CONF_SENSOR_TYPES = "sensor_types"
CONF_EDIT_SENSORS = "edit_sensors"
BACKUP_KEYS = ("running", "state", "started_at", "last_success", "problem")
SERVER_SECTIONS = (
    "meta",
    "operating_system",
    "utilization",
    "resources",
    "components",
    "additional_php_interpreters",
    "ports",
)


@cache
def sensor_keys(category):
    keys = list(FIELDS[category])
    if category == "server":
        keys += [
            "uptime",
            "_ports.service",
            "_ports.port",
            "_ports.protocol",
            "_ports.status",
            "_php.version",
            "_php.version_full",
        ]
    elif category == "backups":
        keys += list(BACKUP_KEYS)
    elif category == "clients":
        for group in ("stats", "traffic"):
            keys += [f"{group}.{key}" for key in FIELDS[f"client_{group}"]]
    elif category == "domains":
        keys += [f"dns.{key}" for key in FIELDS["dns"]]
    if category not in ("server", "backups", "ping"):
        keys.append("count")
    return tuple(keys)


@cache
def sensor_key_set(category):
    return frozenset(sensor_keys(category))


def sensor_option(key):
    """Selector translation IDs must not contain dots or start with underscores."""
    return "sensor_" + key.lstrip("_").replace(".", "_")


@cache
def sensor_options(category):
    return {sensor_option(key): key for key in sensor_keys(category)}


def chosen_sensors(options, category):
    configured = options.get(CONF_SENSOR_TYPES, {}).get(category)
    all_keys = sensor_key_set(category)
    return all_keys if configured is None else frozenset(configured) & all_keys


def selection_key(category, path, identity=None):
    if category == "server" and identity:
        if identity.startswith("port_"):
            return f"_ports.{path}"
        if identity.startswith("php_"):
            return f"_php.{path}"
    return path


def sensor_enabled(options, category, path, identity=None):
    return selection_key(category, path, identity) in chosen_sensors(options, category)


def required_server_sections(options):
    result = set()
    for key in chosen_sensors(options, "server"):
        if key == "uptime":
            result.add("meta")
        elif key.startswith("_ports."):
            result.add("ports")
        elif key.startswith("_php."):
            result.add("additional_php_interpreters")
        elif (section := key.split(".", 1)[0]) in SERVER_SECTIONS:
            result.add(section)
    return result


def field_for_unique_id(host, unique_id):
    prefix = f"{host}_category_"
    if unique_id.startswith(prefix):
        parts = unique_id[len(prefix) :].split("|", 2)
        if len(parts) == 3:
            category, identity, path = parts
            return category, selection_key(category, path, identity)
    if unique_id.startswith(f"{host}_repository_"):
        for key in sorted(BACKUP_KEYS, key=len, reverse=True):
            if unique_id.endswith(f"_{key}"):
                return "backups", key
    elif unique_id.startswith(f"{host}_"):
        return "server", unique_id[len(host) + 1 :]
    return None
