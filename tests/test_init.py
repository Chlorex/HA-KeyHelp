"""Verify entities, discovery, failure isolation and unloading."""

from datetime import timedelta
from unittest.mock import AsyncMock, patch

from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.keyhelp.api import KeyHelpError
from custom_components.keyhelp.const import DOMAIN


async def test_two_servers_keep_request_keys_after_reload(hass, aioclient_mock, server_data):
    """Use the real client and shared HA session, including identical repository IDs."""
    entries = []
    for host, key in [("one.example.com", "KEY_ONE"), ("two.example.com", "KEY_TWO")]:
        aioclient_mock.get(f"https://{host}/api/v2/server", json=server_data)
        aioclient_mock.get(
            f"https://{host}/api/v2/backups/operations",
            json=[
                {
                    "id_repository": 3,
                    "type": "backup",
                    "state": "processing",
                    "started_at": "2026-12-01T10:00:00Z",
                },
            ],
        )
        entry = MockConfigEntry(
            domain=DOMAIN, unique_id=host, title=host, data={"host": host, "api_key": key}
        )
        entry.add_to_hass(hass)
        entries.append(entry)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entries[0].runtime_data.server.client is not entries[1].runtime_data.server.client
    assert len(hass.states.async_all()) == 34
    # Poll the first server again after adding the second, then reload the second.
    await entries[0].runtime_data.server.async_refresh()
    await entries[0].runtime_data.backups.async_refresh()
    assert await hass.config_entries.async_reload(entries[1].entry_id)
    await hass.async_block_till_done()
    await entries[0].runtime_data.server.async_refresh()
    expected = {"one.example.com": "KEY_ONE", "two.example.com": "KEY_TWO"}
    for _, url, _, headers in aioclient_mock.mock_calls:
        assert headers["X-API-Key"] == expected[url.host]
    assert entries[0].data["api_key"] == "KEY_ONE"
    assert entries[1].data["api_key"] == "KEY_TWO"


async def test_setup_discovery_and_isolation(hass, server_data, backup_data):
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="panel.example.com",
        data={"host": "panel.example.com", "api_key": "SECRET"},
    )
    entry.add_to_hass(hass)
    with (
        patch(
            "custom_components.keyhelp.api.KeyHelpClient.server",
            new=AsyncMock(return_value=server_data),
        ) as server,
        patch(
            "custom_components.keyhelp.api.KeyHelpClient.backups",
            new=AsyncMock(return_value=backup_data),
        ) as backups,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        states = hass.states.async_all()
        assert len(states) == 22
        assert any(s.state == "23.5" for s in states)
        assert "PRIVATE DATA" not in str(states)
        assert entry.runtime_data.server.update_interval == timedelta(minutes=5)

        server.side_effect = KeyHelpError
        backups.return_value = backup_data + [
            {
                "id_repository": 9,
                "type": "backup",
                "state": "processing",
                "started_at": "2026-12-04T00:00:00Z",
            }
        ]
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=6))
        await hass.async_block_till_done()
        assert len(hass.states.async_all()) == 27
        assert not entry.runtime_data.server.last_update_success
        assert entry.runtime_data.backups.last_update_success
        assert all(
            s.state == "unavailable" for s in hass.states.async_all() if "cpu" in s.entity_id
        )
        server.side_effect = None
        await entry.runtime_data.server.async_refresh()
        await hass.async_block_till_done()
        assert entry.runtime_data.server.last_update_success
        hass.config_entries.async_update_entry(entry, options={"scan_interval": 1})
        await hass.async_block_till_done()
        assert entry.runtime_data.server.update_interval == timedelta(minutes=1)
        assert entry.runtime_data.backups.update_interval == timedelta(minutes=1)
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_setup_during_backup_outage(hass, server_data):
    entry = MockConfigEntry(domain=DOMAIN, data={"host": "panel.example.com", "api_key": "SECRET"})
    entry.add_to_hass(hass)
    with (
        patch(
            "custom_components.keyhelp.api.KeyHelpClient.server",
            new=AsyncMock(return_value=server_data),
        ),
        patch(
            "custom_components.keyhelp.api.KeyHelpClient.backups",
            new=AsyncMock(side_effect=KeyHelpError),
        ),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert len(hass.states.async_all()) == 12
        assert entry.runtime_data.server.last_update_success
        assert not entry.runtime_data.backups.last_update_success
