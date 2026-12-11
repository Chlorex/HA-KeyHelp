"""Two-step setup, reauthentication and polling options."""

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_API_KEY, CONF_HOST
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .api import (
    AccessDenied,
    CertificateError,
    InvalidAuth,
    KeyHelpClient,
    KeyHelpError,
    normalize_host,
)
from .const import CONF_INTERVAL, DEFAULT_INTERVAL, DOMAIN

KEY_SCHEMA = vol.Schema(
    {vol.Required(CONF_API_KEY): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))}
)


def interval_minutes(value):
    """Reject fractions instead of silently truncating them."""
    try:
        number = float(value)
    except (ValueError, TypeError) as err:
        raise vol.Invalid("Expected whole minutes") from err
    if isinstance(value, bool) or not number.is_integer() or not 1 <= number <= 60:
        raise vol.Invalid("Expected whole minutes between 1 and 60")
    return int(number)


class KeyHelpConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure a KeyHelp origin and API key."""

    VERSION = 1
    _host: str

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                self._host = normalize_host(user_input[CONF_HOST])
            except ValueError, UnicodeError:
                errors[CONF_HOST] = "invalid_host"
            else:
                await self.async_set_unique_id(self._host)
                self._abort_if_unique_id_configured()
                return await self.async_step_credentials()
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema({vol.Required(CONF_HOST): str}), errors=errors
        )

    async def _validate_key(self, api_key):
        if not api_key.strip():
            return "invalid_auth"
        client = KeyHelpClient(async_get_clientsession(self.hass), self._host, api_key.strip())
        try:
            await client.server()
            await client.backups()
        except InvalidAuth:
            return "invalid_auth"
        except AccessDenied:
            return "access_denied"
        except CertificateError:
            return "certificate_error"
        except KeyHelpError:
            return "cannot_connect"
        return None

    async def async_step_credentials(self, user_input=None):
        errors = {}
        if user_input is not None:
            if error := await self._validate_key(user_input[CONF_API_KEY]):
                errors["base"] = error
            else:
                return self.async_create_entry(
                    title=self._host,
                    data={CONF_HOST: self._host, CONF_API_KEY: user_input[CONF_API_KEY].strip()},
                )
        return self.async_show_form(
            step_id="credentials",
            data_schema=KEY_SCHEMA,
            errors=errors,
            description_placeholders={
                "api_url": f"https://{self._host}/index.php?page=admin_api&action=add",
                "host": self._host,
            },
        )

    async def async_step_reauth(self, entry_data):
        # Bind credential updates to the entry selected by Home Assistant.
        self._host = self._get_reauth_entry().data[CONF_HOST]
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        errors = {}
        if user_input is not None:
            if error := await self._validate_key(user_input[CONF_API_KEY]):
                errors["base"] = error
            else:
                return self.async_update_reload_and_abort(
                    self._get_reauth_entry(),
                    data_updates={CONF_API_KEY: user_input[CONF_API_KEY].strip()},
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=KEY_SCHEMA,
            errors=errors,
            description_placeholders={"host": self._host},
        )

    async def async_step_reconfigure(self, user_input=None):
        """Change only the API key of the selected server entry."""
        entry = self._get_reconfigure_entry()
        self._host = entry.data[CONF_HOST]
        errors = {}
        if user_input is not None:
            if error := await self._validate_key(user_input[CONF_API_KEY]):
                errors["base"] = error
            else:
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates={CONF_API_KEY: user_input[CONF_API_KEY].strip()},
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=KEY_SCHEMA,
            errors=errors,
            description_placeholders={
                "host": self._host,
                "api_url": f"https://{self._host}/index.php?page=admin_api&action=add",
            },
        )

    @staticmethod
    def async_get_options_flow(config_entry):
        return KeyHelpOptionsFlow()


class KeyHelpOptionsFlow(config_entries.OptionsFlow):
    """Configure the common update interval in minutes."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_INTERVAL,
                        default=self.config_entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL),
                    ): interval_minutes,
                }
            ),
        )
