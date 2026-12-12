"""Verify category cleanup and bounded per-entity work without timing assertions."""

import asyncio
from unittest.mock import patch

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import async_get_platforms
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.keyhelp.catalog import sync_category_entities
from custom_components.keyhelp.work_queue import EntityWorkQueue

BASE = "https://panel.example.com/api/v2/"


async def test_cleanup_removes_old_disabled_entities_only_from_selected_hub(hass):
    entry = MockConfigEntry(
        domain="keyhelp",
        unique_id="panel.example.com",
        data={"host": "panel.example.com", "api_key": "KEY"},
        options={"categories": []},
    )
    other = MockConfigEntry(
        domain="keyhelp",
        unique_id="other.example.com",
        data={"host": "other.example.com", "api_key": "OTHER"},
        options={"categories": ["domains"]},
    )
    entry.add_to_hass(hass)
    other.add_to_hass(hass)
    entities, devices = er.async_get(hass), dr.async_get(hass)
    device = devices.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={("keyhelp", "panel.example.com_category_domains|1")},
        name="Domain",
    )
    keeper = entities.async_get_or_create(
        "sensor", "keyhelp", "other.example.com_category_domains|1|domain", config_entry=other
    )
    for index in range(1294):
        entity = entities.async_get_or_create(
            "sensor",
            "keyhelp",
            f"panel.example.com_category_domains|{index}|domain",
            config_entry=entry,
            device_id=device.id,
            disabled_by=er.RegistryEntryDisabler.INTEGRATION,
        )
        entities.async_update_entity_options(
            entity.entity_id, "keyhelp", {"category_disabled": True}
        )
    with patch("custom_components.keyhelp.work_queue.BATCH_DELAY", 0):
        await sync_category_entities(hass, entry)
        await hass.async_block_till_done()
    assert er.async_entries_for_config_entry(entities, entry.entry_id) == []
    assert devices.async_get(device.id) is None
    assert entities.async_get(keeper.entity_id) is not None


async def test_unchanged_entities_do_not_write_state_when_neighbor_changes(hass, aioclient_mock):
    # Enough objects to reproduce a category-wide fan-out, without slow real timers.
    data = [
        {"id": i, "domain": f"example{i}.com", "id_parent_domain": 1, "is_disabled": False}
        for i in range(250)
    ]
    aioclient_mock.get(BASE + "domains", json=data)
    entry = MockConfigEntry(
        domain="keyhelp",
        unique_id="panel.example.com",
        data={"host": "panel.example.com", "api_key": "KEY"},
        options={"categories": ["domains"]},
    )
    entry.add_to_hass(hass)
    with patch("custom_components.keyhelp.work_queue.BATCH_DELAY", 0):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        registered = [
            entity
            for platform in async_get_platforms(hass, "keyhelp")
            for entity in platform.entities.values()
        ]
        assert len(registered) == 1001
        writes = []
        with (
            patch(
                "custom_components.keyhelp.monitor_entity.MonitorSensor.async_write_ha_state",
                side_effect=lambda: writes.append("sensor"),
            ),
            patch(
                "custom_components.keyhelp.monitor_entity.MonitorBinarySensor.async_write_ha_state",
                side_effect=lambda: writes.append("binary"),
            ),
        ):
            await entry.runtime_data.categories["domains"].async_refresh()
            await hass.async_block_till_done()
            assert writes == []
            aioclient_mock.clear_requests()
            changed = [
                {**item, "is_disabled": True} if item["id"] == 1 else dict(item) for item in data
            ]
            aioclient_mock.get(BASE + "domains", json=changed)
            await entry.runtime_data.categories["domains"].async_refresh()
            await hass.async_block_till_done()
            assert writes == ["binary"]


async def test_work_queue_batches_adds_and_coalesces_updates(hass):
    queue = EntityWorkQueue(hass)
    batches = []

    # A normal entity object has object identity and can be coalesced in a set.
    class Entity:
        def _write_changed_state(self):
            batches.append("update")

    entity = Entity()
    with patch("custom_components.keyhelp.work_queue.BATCH_DELAY", 0):
        queue.wrap_add(lambda items: batches.append(len(items)))(range(45))
        queue.update(entity)
        queue.update(entity)
        await hass.async_block_till_done()
    assert batches == [20, 20, 5, "update"]
    queue.cancel()
    queue.wrap_add(lambda items: batches.append("late"))([1])
    assert batches == [20, 20, 5, "update"]


async def test_cancel_stops_pending_registration(hass):
    queue = EntityWorkQueue(hass)
    added = []
    queue.wrap_add(lambda items: added.extend(items))(range(100))
    queue.cancel()
    await asyncio.sleep(0)
    assert added == []


async def test_failed_entity_does_not_block_queue(hass, caplog):
    queue = EntityWorkQueue(hass)
    writes = []

    class Broken:
        def _write_changed_state(self):
            raise ValueError("Invalid measurement")

    class Healthy:
        def _write_changed_state(self):
            writes.append("healthy")

    queue.update(Broken())
    queue.update(Healthy())
    await hass.async_block_till_done()
    assert writes == ["healthy"]
    assert not queue.pending
    assert "Error writing a KeyHelp entity state" in caplog.text


async def test_availability_changes_are_not_suppressed(hass, aioclient_mock):
    data = [{"id": 1, "email": "one@example.com", "size": 1000}]
    aioclient_mock.get(BASE + "emails", json=data)
    entry = MockConfigEntry(
        domain="keyhelp",
        unique_id="panel.example.com",
        data={"host": "panel.example.com", "api_key": "KEY"},
        options={"categories": ["emails"]},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", "keyhelp", "panel.example.com_category_emails|1|size"
    )
    aioclient_mock.clear_requests()
    aioclient_mock.get(BASE + "emails", status=500)
    await entry.runtime_data.categories["emails"].async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == "unavailable"
    aioclient_mock.clear_requests()
    aioclient_mock.get(BASE + "emails", json=data)
    await entry.runtime_data.categories["emails"].async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state != "unavailable"
