"""Verify default presentation and preservation of original numeric measurements."""

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.keyhelp.const import DOMAIN


@pytest.mark.parametrize("custom_unit", [None, "GiB"])
async def test_existing_default_units_update_but_custom_units_survive(
    hass, server_data, custom_unit
):
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="panel.example.com",
        data={"host": "panel.example.com", "api_key": "KEY"},
    )
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    registered = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        "panel.example.com_utilization.memory.used",
        config_entry=entry,
        unit_of_measurement="B",
    )
    registry.async_update_entity_options(
        registered.entity_id, "sensor.private", {"suggested_unit_of_measurement": "B"}
    )
    if custom_unit:
        registry.async_update_entity_options(
            registered.entity_id, "sensor", {"unit_of_measurement": custom_unit}
        )
    with (
        patch(
            "custom_components.keyhelp.api.KeyHelpClient.server",
            new=AsyncMock(return_value=server_data),
        ),
        patch(
            "custom_components.keyhelp.api.KeyHelpClient.backups", new=AsyncMock(return_value=[])
        ),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert hass.states.get(registered.entity_id).attributes["unit_of_measurement"] == (
        custom_unit or "GB"
    )


async def test_default_units_precision_and_duration(hass, server_data):
    server_data["utilization"]["memory"].update(used=4_000_000_000, total=16_000_000_000)
    server_data["utilization"]["disk_space"].update(
        used=250_000_000_000, total=1_000_000_000_000, percent=25.123456
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="panel.example.com",
        data={"host": "panel.example.com", "api_key": "KEY"},
    )
    entry.add_to_hass(hass)
    with (
        patch(
            "custom_components.keyhelp.api.KeyHelpClient.server",
            new=AsyncMock(return_value=server_data),
        ),
        patch(
            "custom_components.keyhelp.api.KeyHelpClient.backups", new=AsyncMock(return_value=[])
        ),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    registry = er.async_get(hass)

    def state(key):
        entity_id = registry.async_get_entity_id("sensor", DOMAIN, f"panel.example.com_{key}")
        return hass.states.get(entity_id), registry.async_get(entity_id)

    for key, expected in [
        ("utilization.memory.used", 4),
        ("utilization.memory.total", 16),
        ("utilization.disk_space.used", 250),
        ("utilization.disk_space.total", 1000),
    ]:
        reading, _ = state(key)
        assert reading.attributes["unit_of_measurement"] == "GB"
        assert float(reading.state) == expected
    percent, entity = state("utilization.disk_space.percent")
    assert percent.state == "25.123456"  # Display precision must not round recorder data.
    assert entity.options["sensor"]["suggested_display_precision"] == 2
    uptime, _ = state("uptime")
    assert uptime.state == "1 d 2 h 3 min"
    assert "unit_of_measurement" not in uptime.attributes
    assert "device_class" not in uptime.attributes
    assert uptime.attributes["uptime_seconds"] == 93784
