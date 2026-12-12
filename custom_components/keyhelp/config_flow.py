"""Two-step setup, reauthentication and polling options."""

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_API_KEY, CONF_HOST
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import (
    AccessDenied,
    CertificateError,
    InvalidAuth,
    KeyHelpClient,
    KeyHelpError,
    normalize_host,
)
from .catalog import (
    CATEGORIES,
    CONF_CATEGORIES,
    LEGACY_CATEGORIES,
    categories_to_poll,
    selected_categories,
)
from .const import (
    CONF_INTERVAL,
    CONF_IP_VERSION,
    DEFAULT_INTERVAL,
    DEFAULT_IP_VERSION,
    DOMAIN,
    IP_FAMILIES,
)
from .monitoring import fetch_category
from .selection_flow import SensorSelectionFlow
from .sensor_selection import CONF_EDIT_SENSORS, CONF_SENSOR_TYPES, required_server_sections

IP_SELECTOR = SelectSelector(
    SelectSelectorConfig(
        options=list(IP_FAMILIES),
        mode=SelectSelectorMode.DROPDOWN,
        translation_key="ip_version",
    )
)
CATEGORY_SELECTOR = SelectSelector(
    SelectSelectorConfig(
        options=list(CATEGORIES),
        multiple=True,
        mode=SelectSelectorMode.LIST,
        translation_key="categories",
    )
)


def key_schema(ip_version=DEFAULT_IP_VERSION, categories=None):
    fields = {
        vol.Required(CONF_API_KEY): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        ),
        vol.Optional(CONF_IP_VERSION, default=ip_version): IP_SELECTOR,
    }
    if categories is not None:
        fields[vol.Required(CONF_CATEGORIES, default=list(categories))] = CATEGORY_SELECTOR
        fields[vol.Optional(CONF_EDIT_SENSORS, default=False)] = BooleanSelector()
    return vol.Schema(fields)


def interval_minutes(value):
    """Reject fractions instead of silently truncating them."""
    try:
        number = float(value)
    except (ValueError, TypeError) as err:
        raise vol.Invalid("Expected whole minutes") from err
    if isinstance(value, bool) or not number.is_integer() or not 1 <= number <= 60:
        raise vol.Invalid("Expected whole minutes between 1 and 60")
    return int(number)


class KeyHelpConfigFlow(SensorSelectionFlow, config_entries.ConfigFlow, domain=DOMAIN):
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

    async def _validate_key(
        self, api_key, ip_version=DEFAULT_IP_VERSION, categories=None, options=None
    ):
        if not api_key.strip():
            return "invalid_auth"
        client = KeyHelpClient(
            async_get_clientsession(self.hass, family=IP_FAMILIES[ip_version]),
            self._host,
            api_key.strip(),
        )
        try:
            enabled = (
                categories_to_poll(options)
                if options is not None
                else (LEGACY_CATEGORIES if categories is None else categories)
            )
            for category in CATEGORIES:
                if category not in enabled:
                    continue
                if category == "server":
                    if options is not None and CONF_SENSOR_TYPES in options:
                        await client.server(sections=required_server_sections(options))
                    else:
                        await client.server(
                            full=True
                        ) if categories is not None else await client.server()
                elif category == "backups":
                    await client.backups()
                else:
                    await fetch_category(client, category, details=False)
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
        ip_version = (
            user_input.get(CONF_IP_VERSION, DEFAULT_IP_VERSION)
            if user_input
            else DEFAULT_IP_VERSION
        )
        if user_input is not None:
            self._pending_api_key = user_input[CONF_API_KEY].strip()
            self._selection_options = {
                **getattr(self, "_selection_options", {}),
                CONF_IP_VERSION: ip_version,
                CONF_CATEGORIES: user_input.get(CONF_CATEGORIES, list(CATEGORIES)),
            }
            if user_input.get(CONF_EDIT_SENSORS) and self._pending_api_key:
                return await self.async_step_sensor_categories()
            if error := await self._validate_key(
                user_input[CONF_API_KEY],
                user_input.get(CONF_IP_VERSION, DEFAULT_IP_VERSION),
                user_input.get(CONF_CATEGORIES, list(CATEGORIES)),
                self._selection_options,
            ):
                errors["base"] = error
            else:
                return self.async_create_entry(
                    title=self._host,
                    data={CONF_HOST: self._host, CONF_API_KEY: user_input[CONF_API_KEY].strip()},
                    options=self._selection_options,
                )
        return self.async_show_form(
            step_id="credentials",
            data_schema=key_schema(
                ip_version,
                user_input.get(CONF_CATEGORIES, list(CATEGORIES))
                if user_input
                else list(CATEGORIES),
            ),
            errors=errors,
            description_placeholders={
                "api_url": f"https://{self._host}/index.php?page=admin_api&action=add",
                "host": self._host,
            },
        )

    async def _finish_sensor_selection(self):
        error = await self._validate_key(
            self._pending_api_key,
            self._selection_options[CONF_IP_VERSION],
            options=self._selection_options,
        )
        if error:
            return self.async_show_form(
                step_id="credentials",
                data_schema=key_schema(
                    self._selection_options[CONF_IP_VERSION],
                    self._selection_options[CONF_CATEGORIES],
                ),
                errors={"base": error},
                description_placeholders={
                    "host": self._host,
                    "api_url": f"https://{self._host}/index.php?page=admin_api&action=add",
                },
            )
        return self.async_create_entry(
            title=self._host,
            data={CONF_HOST: self._host, CONF_API_KEY: self._pending_api_key},
            options=self._selection_options,
        )

    async def async_step_reauth(self, entry_data):
        # Bind credential updates to the entry selected by Home Assistant.
        self._host = self._get_reauth_entry().data[CONF_HOST]
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        errors = {}
        entry = self._get_reauth_entry()
        ip_version = entry.options.get(CONF_IP_VERSION, DEFAULT_IP_VERSION)
        if user_input is not None:
            ip_version = user_input.get(CONF_IP_VERSION, ip_version)
            if error := await self._validate_key(
                user_input[CONF_API_KEY],
                ip_version,
                sorted(selected_categories(entry)),
                entry.options,
            ):
                errors["base"] = error
            else:
                return self._update_credentials(entry, user_input[CONF_API_KEY], ip_version)
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=key_schema(ip_version),
            errors=errors,
            description_placeholders={"host": self._host},
        )

    async def async_step_reconfigure(self, user_input=None):
        """Change only the API key of the selected server entry."""
        entry = self._get_reconfigure_entry()
        self._host = entry.data[CONF_HOST]
        errors = {}
        ip_version = entry.options.get(CONF_IP_VERSION, DEFAULT_IP_VERSION)
        if user_input is not None:
            ip_version = user_input.get(CONF_IP_VERSION, ip_version)
            if error := await self._validate_key(
                user_input[CONF_API_KEY],
                ip_version,
                sorted(selected_categories(entry)),
                entry.options,
            ):
                errors["base"] = error
            else:
                return self._update_credentials(entry, user_input[CONF_API_KEY], ip_version)
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=key_schema(ip_version),
            errors=errors,
            description_placeholders={
                "host": self._host,
                "api_url": f"https://{self._host}/index.php?page=admin_api&action=add",
            },
        )

    def _update_credentials(self, entry, api_key, ip_version):
        updates = {
            "data_updates": {CONF_API_KEY: api_key.strip()},
            "options": {**entry.options, CONF_IP_VERSION: ip_version},
        }
        # A loaded entry's update listener already schedules its reload.
        if entry.update_listeners and hasattr(self, "async_update_and_abort"):
            return self.async_update_and_abort(entry, **updates)
        return self.async_update_reload_and_abort(entry, **updates)

    @staticmethod
    def async_get_options_flow(config_entry):
        return KeyHelpOptionsFlow()


class KeyHelpOptionsFlow(SensorSelectionFlow, config_entries.OptionsFlow):
    """Configure the common update interval in minutes."""

    async def async_step_init(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                minutes = interval_minutes(user_input[CONF_INTERVAL])
            except vol.Invalid:
                errors[CONF_INTERVAL] = "invalid_interval"
            else:
                options = {**self.config_entry.options, **user_input, CONF_INTERVAL: minutes}
                edit = options.pop(CONF_EDIT_SENSORS, False)
                if edit:
                    self._selection_options = options
                    return await self.async_step_sensor_categories()
                return self.async_create_entry(
                    title="",
                    data=options,
                )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_INTERVAL,
                        default=self.config_entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL),
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=1,
                            max=60,
                            step=1,
                            mode=NumberSelectorMode.BOX,
                        )
                    ),
                    vol.Required(
                        CONF_IP_VERSION,
                        default=self.config_entry.options.get(CONF_IP_VERSION, DEFAULT_IP_VERSION),
                    ): IP_SELECTOR,
                    vol.Required(
                        CONF_CATEGORIES, default=sorted(selected_categories(self.config_entry))
                    ): CATEGORY_SELECTOR,
                    vol.Optional(CONF_EDIT_SENSORS, default=False): BooleanSelector(),
                }
            ),
            errors=errors,
        )

    async def _finish_sensor_selection(self):
        return self.async_create_entry(title="", data=self._selection_options)
