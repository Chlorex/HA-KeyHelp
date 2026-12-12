"""Read collection data and materialize safe monitoring fields only."""

import asyncio
import hashlib

from .api import KeyHelpError
from .catalog import CATEGORIES, FIELDS
from .sensor_selection import selection_key

SERVER_SECTIONS = (
    "meta",
    "operating_system",
    "utilization",
    "resources",
    "components",
    "additional_php_interpreters",
    "ports",
)


def get_path(data, path):
    for part in path.split(".") if isinstance(path, str) else path:
        if not isinstance(data, dict):
            return None
        data = data.get(part)
    return data


def clean_array(value, spec):
    """Limit object arrays to documented non-secret properties."""
    if not isinstance(value, list):
        return []
    properties = spec.get("properties")
    if properties is None:
        return [v for v in value if isinstance(v, (str, int, float, bool))]
    return [
        {
            key: item[key]
            for key in properties
            if key in item and isinstance(item[key], (str, int, float, bool, type(None)))
        }
        for item in value
        if isinstance(item, dict)
    ]


def safe_object(data, schema):
    """Whitelist fields before storing responses in coordinator memory."""
    result = {}
    for path, spec in FIELDS[schema].items():
        value = get_path(data, path)
        if value is None:
            continue
        if spec["type"] == "array":
            value = clean_array(value, spec)
        elif not isinstance(value, (str, int, float, bool)):
            continue
        parts = path.split(".")
        target = result
        for part in parts[:-1]:
            target = target.setdefault(part, {})
        target[parts[-1]] = value
    return result


async def fetch_category(client, category, *, details=True, sensor_types=None):
    """Fetch only the selected category; list responses already include details."""
    endpoint = CATEGORIES[category][2]
    if category == "ping":
        data = await client.get_monitoring(endpoint)
        if not isinstance(data, dict):
            raise KeyHelpError("Invalid ping response")
        return {"api": safe_object(data, "ping")}
    raw = await client.get_monitoring(endpoint)
    if not isinstance(raw, list) or not all(isinstance(item, dict) for item in raw):
        raise KeyHelpError("Invalid collection response")
    schema = category

    async def load_item(item):
        identity = item.get("id")
        if category == "fail2ban":
            identity = hashlib.sha256(f"{item.get('ip')}|{item.get('jail')}".encode()).hexdigest()[
                :20
            ]
        if isinstance(identity, bool) or not isinstance(identity, (int, str)):
            return None
        data = safe_object(item, schema)
        if details and category == "clients" and isinstance(identity, int):
            for extra, suffix in (("stats", "stats"), ("traffic", "traffic")):
                if sensor_types is not None and not any(
                    key.startswith(extra + ".") for key in sensor_types
                ):
                    continue
                try:
                    extra_data = await client.get_monitoring(f"clients/{identity}/{suffix}")
                    if not isinstance(extra_data, dict):
                        raise KeyHelpError("Invalid client detail")
                    data[extra] = safe_object(extra_data, f"client_{extra}")
                except KeyHelpError as err:
                    client.report_detail_failure(f"clients/{identity}/{suffix}", err)
        if (
            details
            and category == "domains"
            and isinstance(identity, int)
            and not item.get("is_subdomain")
            and not item.get("id_parent_domain")
            and (sensor_types is None or any(key.startswith("dns.") for key in sensor_types))
        ):
            try:
                dns = await client.get_monitoring(f"dns/{identity}")
                if not isinstance(dns, dict):
                    raise KeyHelpError("Invalid DNS response")
                data["dns"] = safe_object(dns, "dns")
            except KeyHelpError as err:
                client.report_detail_failure(f"dns/{identity}", err)
        return str(identity), data

    items = await asyncio.gather(*(load_item(item) for item in raw))
    return dict(item for item in items if item is not None)


def readings(category, data, *, sensor_types=None):
    """Yield fields by object, preserving keys for transiently missing data."""
    specs = dict(FIELDS[category])
    if category == "clients":
        for group in ("stats", "traffic"):
            specs.update(
                {f"{group}.{key}": value for key, value in FIELDS[f"client_{group}"].items()}
            )
    if category == "domains":
        specs.update({f"dns.{key}": value for key, value in FIELDS["dns"].items()})
    if sensor_types is not None:
        specs = {key: value for key, value in specs.items() if key in sensor_types}
    for identity, item in data.items():
        for path, spec in specs.items():
            if get_path(item, path) is not None:
                yield identity, path, spec
    if category == "server":
        for identity, item in server_extra_objects(data.get("server", {})).items():
            for path, value in item.items():
                if path == "label":
                    continue
                if (
                    sensor_types is not None
                    and selection_key(category, path, identity) not in sensor_types
                ):
                    continue
                yield (
                    identity,
                    path,
                    {
                        "type": "integer" if isinstance(value, int) else "string",
                        "label": f"{item['label']} {path}",
                    },
                )


def server_extra_objects(data):
    result = {}
    for port in data.get("ports", []):
        identity = hashlib.sha256(
            f"{port.get('service')}|{port.get('port')}|{port.get('protocol')}".encode()
        ).hexdigest()[:16]
        result[f"port_{identity}"] = {
            **port,
            "label": f"{port.get('service', 'Port')} ({port.get('port')}/{port.get('protocol')})",
        }
    for php in data.get("additional_php_interpreters", []):
        version = php.get("version")
        if version:
            result[f"php_{version}"] = {**php, "label": f"PHP {version}"}
    return result
