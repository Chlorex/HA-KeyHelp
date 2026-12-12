"""Category selection controls network traffic, entities and response retention."""

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.data_entry_flow import FlowManagerIndexView
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.keyhelp.catalog import CATEGORIES, FIELDS
from custom_components.keyhelp.monitoring import safe_object

BASE = "https://panel.example.com/api/v2/"


def entry_for(hass, categories):
    entry = MockConfigEntry(
        domain="keyhelp",
        unique_id="panel.example.com",
        title="panel.example.com",
        data={"host": "panel.example.com", "api_key": "KEY"},
        options={"categories": categories},
    )
    entry.add_to_hass(hass)
    return entry


async def test_empty_selection_makes_no_requests(hass, aioclient_mock):
    entry = entry_for(hass, [])
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert aioclient_mock.call_count == 0
    assert hass.states.async_all() == []


@pytest.mark.parametrize("category", list(CATEGORIES))
async def test_category_only_fetches_its_endpoints(hass, aioclient_mock, category, server_data):
    endpoint = CATEGORIES[category][2] or (
        "server" if category == "server" else "backups/operations"
    )
    payload = (
        server_data
        if category == "server"
        else ({"response": "pong"} if category == "ping" else [])
    )
    aioclient_mock.get(BASE + endpoint, json=payload)
    entry = entry_for(hass, [category])
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert {str(url).split("?")[0] for _, url, _, _ in aioclient_mock.mock_calls} == {
        BASE + endpoint
    }
    assert set(entry.runtime_data.categories) == {category}


async def test_defaults_all_and_validation_only_selected(hass, aioclient_mock):
    result = await hass.config_entries.flow.async_init(
        "keyhelp", context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"host": "panel.example.com"}
    )
    fields = FlowManagerIndexView(hass.config_entries.flow)._prepare_result_json(result)[
        "data_schema"
    ]
    assert next(f for f in fields if f["name"] == "categories")["default"] == list(CATEGORIES)
    aioclient_mock.get(BASE + "emails", json=[])
    with patch("custom_components.keyhelp.async_setup_entry", new=AsyncMock(return_value=True)):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"api_key": "KEY", "categories": ["emails"]}
        )
        await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].options["categories"] == ["emails"]
    assert [url.path for _, url, _, _ in aioclient_mock.mock_calls] == ["/api/v2/emails"]


@pytest.mark.parametrize("categories", [[], list(CATEGORIES)])
async def test_new_hub_default_all_or_empty_end_to_end(
    hass, aioclient_mock, server_data, categories
):
    expected = set()
    for category in categories:
        endpoint = CATEGORIES[category][2] or (
            "server" if category == "server" else "backups/operations"
        )
        expected.add("/api/v2/" + endpoint)
        payload = (
            server_data
            if category == "server"
            else ({"response": "pong"} if category == "ping" else [])
        )
        aioclient_mock.get(BASE + endpoint, json=payload)
    result = await hass.config_entries.flow.async_init(
        "keyhelp", context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"host": "panel.example.com"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"api_key": "KEY", "categories": categories}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert set(result["result"].runtime_data.categories) == set(categories)
    assert {url.path for _, url, _, _ in aioclient_mock.mock_calls} == expected
    assert aioclient_mock.call_count == len(expected) * 2


async def test_disable_and_reenable_preserves_manual_disables(hass, aioclient_mock):
    aioclient_mock.get(
        BASE + "emails",
        json=[{"id": 1, "email": "one@example.com", "size": 1000, "catch_all": False}],
    )
    entry = entry_for(hass, ["emails"])
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    identifier = "panel.example.com_category_emails|1|size"
    sensor_id = registry.async_get_entity_id("sensor", "keyhelp", identifier)
    manual = registry.async_get_entity_id(
        "sensor", "keyhelp", "panel.example.com_category_emails|1|email"
    )
    assert hass.states.get(sensor_id).attributes["unit_of_measurement"] == "GB"
    registry.async_update_entity(manual, disabled_by=er.RegistryEntryDisabler.USER)
    aioclient_mock.clear_requests()
    hass.config_entries.async_update_entry(entry, options={"categories": []})
    await hass.async_block_till_done()
    assert aioclient_mock.call_count == 0
    assert registry.async_get(sensor_id).disabled_by == er.RegistryEntryDisabler.INTEGRATION
    assert registry.async_get(manual).disabled_by == er.RegistryEntryDisabler.USER
    inactive = hass.states.get(sensor_id)
    assert inactive is None or (
        inactive.state == "unavailable" and inactive.attributes.get("restored")
    )
    aioclient_mock.get(BASE + "emails", json=[{"id": 1, "email": "one@example.com", "size": 2000}])
    hass.config_entries.async_update_entry(entry, options={"categories": ["emails"]})
    await hass.async_block_till_done()
    assert registry.async_get(sensor_id).disabled_by is None
    assert registry.async_get(manual).disabled_by == er.RegistryEntryDisabler.USER
    assert hass.states.get(sensor_id) is not None


async def test_clients_and_dns_details_do_not_fetch_other_categories(hass, aioclient_mock):
    aioclient_mock.get(
        BASE + "clients", json=[{"id": 2, "username": "alice", "password_hash": "SECRET"}]
    )
    aioclient_mock.get(BASE + "clients/2/stats", json={"disk_space": {"value": 1000, "max": 2000}})
    aioclient_mock.get(
        BASE + "clients/2/traffic", json={"http": {"in": 100, "out": 200, "requests": 3}}
    )
    aioclient_mock.get(
        BASE + "domains",
        json=[
            {"id": 3, "id_user": 2, "domain": "example.com", "id_parent_domain": 0},
            {"id": 4, "is_subdomain": True},
        ],
    )
    aioclient_mock.get(
        BASE + "dns/3",
        json={
            "records": {
                "other": [
                    {
                        "host": "@",
                        "type": "A",
                        "ttl": 3600,
                        "value": "192.0.2.1",
                        "password": "SECRET",
                    }
                ]
            }
        },
    )
    entry = entry_for(hass, ["clients", "domains"])
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    paths = {url.path for _, url, _, _ in aioclient_mock.mock_calls}
    assert paths == {
        "/api/v2/clients",
        "/api/v2/clients/2/stats",
        "/api/v2/clients/2/traffic",
        "/api/v2/domains",
        "/api/v2/dns/3",
    }
    assert "SECRET" not in str(entry.runtime_data.categories["clients"].data)
    assert "SECRET" not in str(entry.runtime_data.categories["domains"].data)
    assert "SECRET" not in str(hass.states.async_all())


async def test_partial_category_and_detail_failures_are_isolated(hass, aioclient_mock):
    aioclient_mock.get(BASE + "clients", json=[{"id": 1, "username": "alice"}])
    aioclient_mock.get(BASE + "clients/1/stats", status=403)
    aioclient_mock.get(BASE + "clients/1/traffic", json={"http": {"requests": 42}})
    aioclient_mock.get(BASE + "emails", status=500)
    aioclient_mock.get(BASE + "databases", json=[{"id": 2, "size": 100}])
    entry = entry_for(hass, ["clients", "emails", "databases"])
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.categories["clients"].last_update_success
    assert not entry.runtime_data.categories["emails"].last_update_success
    assert entry.runtime_data.categories["databases"].last_update_success
    assert "stats" not in entry.runtime_data.categories["clients"].data["1"]


def test_secret_and_undocumented_fields_are_not_retained():
    data = {
        "id": 1,
        "name": "cert",
        "components": {"private_key": "SECRET", "certificate": "PEM"},
        "password": "SECRET",
        "unknown": {"password": "SECRET"},
    }
    assert safe_object(data, "certificates") == {"id": 1, "name": "cert"}
    assert all(
        not any(part.startswith("password") or part == "private_key" for part in key.split("."))
        for schema in FIELDS.values()
        for key in schema
    )


def test_generated_field_catalog_is_consistent():
    import json
    from pathlib import Path

    source = Path(__file__).resolve().parents[1] / "custom_components/keyhelp/fields.json"
    assert FIELDS == json.loads(source.read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    "category",
    [key for key in CATEGORIES if key not in ("server", "backups", "clients", "domains", "ping")],
)
async def test_collection_fields_materialize_per_object(hass, aioclient_mock, category):
    payload = {}
    for path, spec in FIELDS[category].items():
        value = (
            ("2026-12-01T10:00:00Z" if spec.get("timestamp") else "example")
            if spec["type"] == "string"
            else (True if spec["type"] == "boolean" else ([] if spec["type"] == "array" else 3))
        )
        target = payload
        parts = path.split(".")
        for part in parts[:-1]:
            target = target.setdefault(part, {})
        target[parts[-1]] = value
    payload["id"] = 1
    aioclient_mock.get(BASE + CATEGORIES[category][2], json=[payload])
    entry = entry_for(hass, [category])
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    entities = er.async_entries_for_config_entry(registry, entry.entry_id)
    assert len(entities) == len(FIELDS[category]) + 1
    assert all(state.state != "unavailable" for state in hass.states.async_all())


async def test_login_links_and_actions_are_never_requested(hass, aioclient_mock):
    from homeassistant.helpers.aiohttp_client import async_get_clientsession

    from custom_components.keyhelp.api import KeyHelpClient, KeyHelpError

    client = KeyHelpClient(async_get_clientsession(hass), "panel.example.com", "KEY")
    for endpoint in ("login/1", "login/name/admin", "server/reboot"):
        with pytest.raises(KeyHelpError):
            await client.get_monitoring(endpoint)
    assert aioclient_mock.call_count == 0


async def test_server_arrays_and_backup_latest_fields(
    hass, aioclient_mock, server_data, backup_data
):
    server_data.update(
        ports=[{"service": "SSH", "port": 22, "protocol": "tcp", "status": "online"}],
        additional_php_interpreters=[{"version": "8.4", "version_full": "8.4.0"}],
        components={"kernel": "6.8"},
    )
    aioclient_mock.get(BASE + "server", json=server_data)
    aioclient_mock.get(BASE + "backups/operations", json=backup_data)
    entry = entry_for(hass, ["server", "backups"])
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    states = hass.states.async_all()
    assert any(state.state == "online" for state in states)
    assert any(state.state == "8.4.0" for state in states)
    assert entry.runtime_data.backups.data["3"]["operation_count"] == 3
    assert entry.runtime_data.backups.data["3"]["latest"]["state"] == "processing"
    assert "PRIVATE DATA" not in str(states)
