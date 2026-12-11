"""Validate the user-facing setup and options."""

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.keyhelp.api import AccessDenied, CertificateError, InvalidAuth, KeyHelpError
from custom_components.keyhelp.const import DOMAIN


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
            result["flow_id"], {"api_key": "SECRET"}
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
            result["flow_id"], {"api_key": "SECRET"}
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
    assert result["data"] == {"scan_interval": minutes}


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
