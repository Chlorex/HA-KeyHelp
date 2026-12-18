"""Per-hub sensor choices control discovery, removal and dependent API requests."""

import json
import re
from pathlib import Path

import pytest
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.data_entry_flow import FlowManagerIndexView
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.keyhelp.catalog import CATEGORIES, categories_to_poll
from custom_components.keyhelp.sensor_selection import (
    chosen_sensors,
    field_for_unique_id,
    required_server_sections,
    sensor_keys,
    sensor_option,
    sensor_options,
)

BASE = "https://panel.example.com/api/v2/"


def make_entry(hass, categories, selections=None, host="panel.example.com"):
    entry = MockConfigEntry(
        domain="keyhelp",
        unique_id=host,
        data={"host": host, "api_key": "KEY"},
        options={
            "categories": categories,
            **({"sensor_types": selections} if selections is not None else {}),
        },
    )
    entry.add_to_hass(hass)
    return entry


def unique_ids(hass, entry):
    return {
        e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    }


def test_default_and_empty_choices():
    assert chosen_sensors({}, "emails") == set(sensor_keys("emails"))
    assert categories_to_poll({"categories": ["emails"], "sensor_types": {"emails": []}}) == set()
    assert required_server_sections(
        {
            "sensor_types": {
                "server": ["uptime", "_ports.status", "_php.version", "utilization.memory.used"]
            }
        }
    ) == {"meta", "ports", "additional_php_interpreters", "utilization"}


@pytest.mark.parametrize(
    ("identifier", "expected"),
    [
        ("panel.example.com_category_server|port_abc|status", ("server", "_ports.status")),
        ("panel.example.com_category_server|php_8.4|version", ("server", "_php.version")),
        (
            "panel.example.com_category_domains|1|dns.records.other",
            ("domains", "dns.records.other"),
        ),
        ("panel.example.com_repository_3_last_success", ("backups", "last_success")),
        ("panel.example.com_utilization.memory.used", ("server", "utilization.memory.used")),
        ("other.example.com_uptime", None),
    ],
)
def test_selection_keys(identifier, expected):
    assert field_for_unique_id("panel.example.com", identifier) == expected


def test_all_selection_keys_have_translations():
    root = Path(__file__).resolve().parents[1] / "custom_components/keyhelp"
    for path in [
        root / "strings.json",
        root / "translations/en.json",
        root / "translations/de.json",
    ]:
        data = json.loads(path.read_text(encoding="utf-8"))
        for category in CATEGORIES:
            assert set(data["selector"][f"sensors_{category}"]["options"]) == set(
                sensor_options(category)
            )
            assert len(sensor_options(category)) == len(sensor_keys(category))
            assert all(
                re.fullmatch(r"(?!.+[_-]{2})(?![_-])[a-z0-9_-]+(?<![_-])", key)
                for key in sensor_options(category)
            )
            for scope in ("config", "options"):
                assert f"select_{category}" in data[scope]["step"]


async def test_options_wizard_serializes_and_saves_only_on_finish(hass):
    entry = make_entry(hass, ["emails", "domains"], {"emails": ["email", "size"]})
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"scan_interval": 10, "edit_sensors": True}
    )
    assert result["menu_options"] == ["select_domains", "select_emails", "finish"]
    view = FlowManagerIndexView(hass.config_entries.options)
    json.dumps(view._prepare_result_json(result))
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "select_emails"}
    )
    payload = view._prepare_result_json(result)
    json.dumps(payload)
    fields = {field["name"]: field for field in payload["data_schema"]}
    assert fields["sensors"]["default"] == [
        sensor_option(key) for key in sensor_keys("emails") if key in ("email", "size")
    ]
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"sensors": [sensor_option("size")]}
    )
    assert entry.options["sensor_types"]["emails"] == ["email", "size"]
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "finish"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "finish"
    assert result["last_step"] is True
    assert entry.options["sensor_types"]["emails"] == ["email", "size"]
    result = await hass.config_entries.options.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["sensor_types"] == {"emails": ["size"]}
    assert entry.options["scan_interval"] == 10
    assert "edit_sensors" not in entry.options
    assert chosen_sensors(entry.options, "domains") == set(sensor_keys("domains"))


async def test_new_hub_selects_sensors_before_any_api_validation(hass, aioclient_mock):
    result = await hass.config_entries.flow.async_init(
        "keyhelp", context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"host": "panel.example.com"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"api_key": "KEY", "categories": ["emails"], "edit_sensors": True}
    )
    assert aioclient_mock.call_count == 0
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "select_emails"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"sensors": [sensor_option("size")]}
    )
    aioclient_mock.get(BASE + "emails", json=[{"id": 1, "email": "one@example.com", "size": 500}])
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "finish"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "finish"
    assert result["last_step"] is True
    assert aioclient_mock.call_count == 0
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    await hass.async_block_till_done()
    entry = result["result"]
    assert unique_ids(hass, entry) == {"panel.example.com_category_emails|1|size"}
    assert {url.path for _, url, _, _ in aioclient_mock.mock_calls} == {"/api/v2/emails"}


@pytest.mark.parametrize("category", list(CATEGORIES))
async def test_bulk_selection_preview_and_commit_per_category(hass, aioclient_mock, category):
    """Both bulk actions replace the list, reset themselves and await final save."""
    first = sensor_keys(category)[0]
    other_category = "domains" if category == "emails" else "emails"
    other_keys = [sensor_keys(other_category)[0]]
    entry = make_entry(
        hass, [category, other_category], {category: [first], other_category: other_keys}
    )
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"scan_interval": 5, "edit_sensors": True}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": f"select_{category}"}
    )
    view = FlowManagerIndexView(hass.config_entries.options)
    for action, submitted, expected in (
        ("all", [], list(sensor_options(category))),
        ("none", [sensor_option(first)], []),
    ):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"sensors": submitted, "selection_action": action}
        )
        assert result["step_id"] == f"select_{category}"
        payload = view._prepare_result_json(result)
        json.dumps(payload)
        fields = {field["name"]: field for field in payload["data_schema"]}
        assert fields["sensors"]["default"] == expected
        assert fields["selection_action"]["default"] == "keep"
        assert entry.options["sensor_types"][category] == [first]
        assert entry.options["sensor_types"][other_category] == other_keys
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"sensors": [], "selection_action": "keep"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "finish"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "finish"
    assert result["last_step"] is True
    result = await hass.config_entries.options.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["sensor_types"] == {category: [], other_category: other_keys}
    assert aioclient_mock.call_count == 0


async def test_bulk_deselection_during_setup_skips_api_validation(hass, aioclient_mock):
    result = await hass.config_entries.flow.async_init(
        "keyhelp", context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"host": "panel.example.com"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"api_key": "KEY", "categories": ["emails"], "edit_sensors": True}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "select_emails"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"selection_action": "none"}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"sensors": []})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "finish"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "finish"
    assert result["last_step"] is True
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].options["sensor_types"] == {"emails": []}
    assert not unique_ids(hass, result["result"])
    assert aioclient_mock.call_count == 0


async def test_removal_all_objects_and_restoration_preserves_other_hub(hass, aioclient_mock):
    payload = [
        {"id": i, "email": f"{i}@example.com", "size": 500, "catch_all": True} for i in (1, 2)
    ]
    aioclient_mock.get(BASE + "emails", json=payload)
    aioclient_mock.get("https://other.example.com/api/v2/emails", json=payload)
    entry = make_entry(hass, ["emails"])
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    other = make_entry(hass, ["emails"], host="other.example.com")
    assert await hass.config_entries.async_setup(other.entry_id)
    await hass.async_block_till_done()
    other_ids = unique_ids(hass, other)
    registry = er.async_get(hass)
    removed = registry.async_get_entity_id(
        "binary_sensor", "keyhelp", "panel.example.com_category_emails|1|catch_all"
    )
    hass.config_entries.async_update_entry(
        entry, options={"categories": ["emails"], "sensor_types": {"emails": ["size"]}}
    )
    await hass.async_block_till_done()
    assert unique_ids(hass, entry) == {
        f"panel.example.com_category_emails|{i}|size" for i in (1, 2)
    }
    assert hass.states.get(removed) is None
    assert registry.async_get(removed) is None
    assert unique_ids(hass, other) == other_ids
    aioclient_mock.clear_requests()
    hass.config_entries.async_update_entry(
        entry, options={"categories": ["emails"], "sensor_types": {"emails": []}}
    )
    await hass.async_block_till_done()
    assert not unique_ids(hass, entry)
    assert aioclient_mock.call_count == 0
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert len(devices) == 1  # Root hub remains; object devices are removed.
    aioclient_mock.get(BASE + "emails", json=payload)
    hass.config_entries.async_update_entry(
        entry, options={"categories": ["emails"], "sensor_types": {"emails": ["size"]}}
    )
    await hass.async_block_till_done()
    assert unique_ids(hass, entry) == {
        f"panel.example.com_category_emails|{i}|size" for i in (1, 2)
    }


@pytest.mark.parametrize("extra", [None, "stats", "traffic"])
async def test_only_selected_client_and_dns_details_are_requested(hass, aioclient_mock, extra):
    aioclient_mock.get(BASE + "clients", json=[{"id": 1, "username": "alice"}])
    aioclient_mock.get(BASE + "domains", json=[{"id": 2, "domain": "example.com"}])
    keys = ["username"]
    expected = {"/api/v2/clients", "/api/v2/domains"}
    if extra:
        key = "stats.disk_space.value" if extra == "stats" else "traffic.http.requests"
        keys.append(key)
        aioclient_mock.get(
            BASE + f"clients/1/{extra}",
            json={"disk_space": {"value": 10}, "http": {"requests": 42}},
        )
        expected.add(f"/api/v2/clients/1/{extra}")
    entry = make_entry(hass, ["clients", "domains"], {"clients": keys, "domains": ["domain"]})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert {url.path for _, url, _, _ in aioclient_mock.mock_calls} == expected
    assert len(unique_ids(hass, entry)) == 2 + bool(extra)


@pytest.mark.parametrize(
    ("key", "section", "payload"),
    [
        ("utilization.memory.used", "utilization", {"utilization": {"memory": {"used": 500}}}),
        ("components.kernel", "components", {"components": {"kernel": "6.8"}}),
        (
            "_ports.status",
            "ports",
            {"ports": [{"service": "SSH", "port": 22, "protocol": "tcp", "status": "online"}]},
        ),
        (
            "_php.version",
            "additional_php_interpreters",
            {"additional_php_interpreters": [{"version": "8.4", "version_full": "8.4.0"}]},
        ),
    ],
)
async def test_server_requests_only_required_sections(hass, aioclient_mock, key, section, payload):
    aioclient_mock.get(BASE + "server", json=payload)
    entry = make_entry(hass, ["server"], {"server": [key]})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert len(unique_ids(hass, entry)) == 1
    query = aioclient_mock.mock_calls[0][1].query
    assert query[section] == "true"
    assert {name for name, value in query.items() if value == "true"} == {section}


async def test_legacy_server_and_backup_sensor_filtering_and_removal(
    hass, aioclient_mock, server_data, backup_data
):
    aioclient_mock.get(BASE + "server", json=server_data)
    aioclient_mock.get(BASE + "backups/operations", json=backup_data)
    entry = make_entry(hass, ["server", "backups"])
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    hass.config_entries.async_update_entry(
        entry,
        options={
            "categories": ["server", "backups"],
            "sensor_types": {"server": ["uptime"], "backups": ["last_success", "problem"]},
        },
    )
    await hass.async_block_till_done()
    ids = unique_ids(hass, entry)
    assert ids == {
        "panel.example.com_uptime",
        *{
            f"panel.example.com_repository_{repo}_{key}"
            for repo in ("3", "7")
            for key in ("last_success", "problem")
        },
    }
