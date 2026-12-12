"""Validate the user-facing setup and options."""

import socket
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.keyhelp.api import AccessDenied, CertificateError, InvalidAuth, KeyHelpError
from custom_components.keyhelp.const import DOMAIN


@pytest.mark.parametrize(
    ("source", "expected_family"),
    [
        (config_entries.SOURCE_USER, socket.AF_INET6),
        (config_entries.SOURCE_REAUTH, socket.AF_INET6),
        (config_entries.SOURCE_RECONFIGURE, socket.AF_INET6),
    ],
)
async def test_ipv6_selection_used_for_validation_and_saved(
    hass, aioclient_mock, server_data, source, expected_family
):
    aioclient_mock.get("https://panel.example.com/api/v2/server", json=server_data)
    aioclient_mock.get("https://panel.example.com/api/v2/backups/operations", json=[])
    entry = None
    context = {"source": source}
    if source != config_entries.SOURCE_USER:
        entry = MockConfigEntry(
            domain=DOMAIN,
            unique_id="panel.example.com",
            data={"host": "panel.example.com", "api_key": "OLD"},
            options={"scan_interval": 12},
        )
        entry.add_to_hass(hass)
        context["entry_id"] = entry.entry_id
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context=context, data=entry.data if source == config_entries.SOURCE_REAUTH else None
    )
    if source == config_entries.SOURCE_USER:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"host": "panel.example.com"}
        )
    with (
        patch(
            "custom_components.keyhelp.config_flow.async_get_clientsession",
            wraps=async_get_clientsession,
        ) as get_session,
        patch("custom_components.keyhelp.async_setup_entry", new=AsyncMock(return_value=True)),
        patch("homeassistant.config_entries.ConfigEntries.async_reload", return_value=True),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                "api_key": "NEW",
                "ip_version": "ipv6",
                **(
                    {"categories": ["server", "backups"]}
                    if source == config_entries.SOURCE_USER
                    else {}
                ),
            },
        )
        await hass.async_block_till_done()
    get_session.assert_called_once_with(hass, family=expected_family)
    saved = result["result"] if entry is None else entry
    assert saved.options["ip_version"] == "ipv6"
    if entry:
        assert saved.options["scan_interval"] == 12


async def test_add_two_hubs_with_overlapping_flows(hass, aioclient_mock, server_data):
    """The Add hub user flow must create a new entry, even with an entry context."""
    first = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    first = await hass.config_entries.flow.async_configure(
        first["flow_id"], {"host": "one.example.com"}
    )
    second = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    second = await hass.config_entries.flow.async_configure(
        second["flow_id"], {"host": "two.example.com"}
    )
    assert first["description_placeholders"]["host"] == "one.example.com"
    assert second["description_placeholders"]["host"] == "two.example.com"
    for host in ("one.example.com", "two.example.com"):
        aioclient_mock.get(f"https://{host}/api/v2/server", json=server_data)
        aioclient_mock.get(f"https://{host}/api/v2/backups/operations", json=[])
    with patch("custom_components.keyhelp.async_setup_entry", new=AsyncMock(return_value=True)):
        first = await hass.config_entries.flow.async_configure(
            first["flow_id"], {"api_key": "KEY_ONE", "categories": ["server", "backups"]}
        )
        second = await hass.config_entries.flow.async_configure(
            second["flow_id"], {"api_key": "KEY_TWO", "categories": ["server", "backups"]}
        )
        await hass.async_block_till_done()
    first_entry, second_entry = first["result"], second["result"]
    assert first_entry.entry_id != second_entry.entry_id
    assert first_entry.data == {"host": "one.example.com", "api_key": "KEY_ONE"}
    assert second_entry.data == {"host": "two.example.com", "api_key": "KEY_TWO"}
    assert len(hass.config_entries.async_entries(DOMAIN)) == 2
    expected = {"one.example.com": "KEY_ONE", "two.example.com": "KEY_TWO"}
    for _, url, _, headers in aioclient_mock.mock_calls:
        assert headers["X-API-Key"] == expected[url.host]


@pytest.mark.parametrize(
    "source", [config_entries.SOURCE_REAUTH, config_entries.SOURCE_RECONFIGURE]
)
async def test_key_change_affects_only_selected_server(hass, aioclient_mock, server_data, source):
    entries = []
    for host, key in [("one.example.com", "KEY_ONE"), ("two.example.com", "KEY_TWO")]:
        entry = MockConfigEntry(domain=DOMAIN, unique_id=host, data={"host": host, "api_key": key})
        entry.add_to_hass(hass)
        entries.append(entry)
    context = {"source": source, "entry_id": entries[1].entry_id}
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context=context,
        data=entries[1].data if source == config_entries.SOURCE_REAUTH else None,
    )
    assert result["description_placeholders"]["host"] == "two.example.com"
    aioclient_mock.get("https://two.example.com/api/v2/server", json=server_data)
    aioclient_mock.get("https://two.example.com/api/v2/backups/operations", json=[])
    with patch("homeassistant.config_entries.ConfigEntries.async_reload", return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"api_key": "KEY_TWO_NEW"}
        )
    assert result["type"] is FlowResultType.ABORT
    assert entries[0].data == {"host": "one.example.com", "api_key": "KEY_ONE"}
    assert entries[1].data == {"host": "two.example.com", "api_key": "KEY_TWO_NEW"}
    assert all(
        url.host == "two.example.com" and headers["X-API-Key"] == "KEY_TWO_NEW"
        for _, url, _, headers in aioclient_mock.mock_calls
    )


@pytest.mark.parametrize("value", [0, 61, 1.5, True, "invalid"])
def test_invalid_interval(value):
    import voluptuous as vol

    from custom_components.keyhelp.config_flow import interval_minutes

    with pytest.raises(vol.Invalid):
        interval_minutes(value)


async def test_two_steps(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"host": "https://Panel.Example.COM/"}
    )
    assert result["step_id"] == "credentials"
    assert (
        result["description_placeholders"]["api_url"]
        == "https://panel.example.com/index.php?page=admin_api&action=add"
    )
    with (
        patch(
            "custom_components.keyhelp.config_flow.KeyHelpClient.server",
            new=AsyncMock(return_value={}),
        ),
        patch(
            "custom_components.keyhelp.config_flow.KeyHelpClient.backups",
            new=AsyncMock(return_value=[]),
        ),
        patch("custom_components.keyhelp.async_setup_entry", new=AsyncMock(return_value=True)),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"api_key": "SECRET", "categories": ["server", "backups"]}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"host": "panel.example.com", "api_key": "SECRET"}


@pytest.mark.parametrize(
    ("exception", "error"),
    [
        (InvalidAuth, "invalid_auth"),
        (AccessDenied, "access_denied"),
        (CertificateError, "certificate_error"),
        (KeyHelpError, "cannot_connect"),
    ],
)
async def test_errors(hass, exception, error):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"host": "panel.example.com"}
    )
    with patch(
        "custom_components.keyhelp.config_flow.KeyHelpClient.server",
        new=AsyncMock(side_effect=exception),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"api_key": "SECRET", "categories": ["server", "backups"]}
        )
    assert result["errors"] == {"base": error}


async def test_invalid_and_duplicate(hass):
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="panel.example.com",
        data={"host": "panel.example.com", "api_key": "SECRET"},
    )
    entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"host": "http://panel.example.com"}
    )
    assert result["errors"] == {"host": "invalid_host"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"host": "panel.example.com"}
    )
    assert result["reason"] == "already_configured"


@pytest.mark.parametrize("minutes", [1, 5, 60])
async def test_options(hass, minutes):
    entry = MockConfigEntry(domain=DOMAIN, data={"host": "panel.example.com", "api_key": "SECRET"})
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"scan_interval": minutes}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {
        "scan_interval": minutes,
        "ip_version": "auto",
        "categories": ["backups", "server"],
    }


async def test_options_form_can_be_serialized_for_frontend(hass):
    """The settings gear must produce JSON, rather than a server-side 500."""
    import json

    from homeassistant.helpers.data_entry_flow import FlowManagerIndexView

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"host": "panel.example.com", "api_key": "KEY"},
        options={"scan_interval": 12, "ip_version": "ipv6"},
    )
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    view = FlowManagerIndexView(hass.config_entries.options)
    payload = view._prepare_result_json(result)
    json.dumps(payload)
    fields = {field["name"]: field for field in payload["data_schema"]}
    assert fields["scan_interval"]["selector"]["number"]["step"] == 1
    assert fields["scan_interval"]["default"] == 12
    assert fields["ip_version"]["default"] == "ipv6"


async def test_options_reject_fractional_minutes(hass):
    entry = MockConfigEntry(domain=DOMAIN, data={"host": "panel.example.com", "api_key": "KEY"})
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"scan_interval": 1.5, "ip_version": "ipv6"}
    )
    assert result["step_id"] == "init"
    assert result["errors"] == {"scan_interval": "invalid_interval"}


async def test_reauth(hass):
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="panel.example.com",
        data={"host": "panel.example.com", "api_key": "OLD"},
    )
    entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_REAUTH, "entry_id": entry.entry_id},
        data=entry.data,
    )
    assert result["step_id"] == "reauth_confirm"
    with (
        patch(
            "custom_components.keyhelp.config_flow.KeyHelpClient.server",
            new=AsyncMock(return_value={}),
        ),
        patch(
            "custom_components.keyhelp.config_flow.KeyHelpClient.backups",
            new=AsyncMock(return_value=[]),
        ),
        patch("homeassistant.config_entries.ConfigEntries.async_reload", return_value=True),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"api_key": "NEW"}
        )
    assert result["reason"] == "reauth_successful"
    assert entry.data["api_key"] == "NEW"
