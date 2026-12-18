"""Shared sensor type selection wizard for onboarding and options."""

import voluptuous as vol
from homeassistant.helpers.selector import SelectSelector, SelectSelectorConfig, SelectSelectorMode

from .catalog import CATEGORIES, CONF_CATEGORIES, categories_to_poll
from .sensor_selection import CONF_SENSOR_TYPES, chosen_sensors, sensor_option, sensor_options


class SensorSelectionFlow:
    """Edit a pending options copy; only the Finish action commits changes."""

    async def async_step_sensor_categories(self, user_input=None):
        categories = self._selection_options.get(CONF_CATEGORIES, [])
        return self.async_show_menu(
            step_id="sensor_categories",
            menu_options=[
                *[f"select_{key}" for key in CATEGORIES if key in categories],
                "finish",
            ],
        )

    async def _async_select_sensor_types(self, category, user_input=None):
        if user_input is not None:
            selections = dict(self._selection_options.get(CONF_SENSOR_TYPES, {}))
            options = sensor_options(category)
            action = user_input.get("selection_action", "keep")
            if action == "all":
                selections[category] = list(options.values())
            elif action == "none":
                selections[category] = []
            else:
                selections[category] = [options[key] for key in user_input["sensors"]]
            self._selection_options[CONF_SENSOR_TYPES] = selections
            if action in ("all", "none"):
                return await self._async_select_sensor_types(category)
            return await self.async_step_sensor_categories()
        return self.async_show_form(
            step_id=f"select_{category}",
            data_schema=vol.Schema(
                {
                    vol.Optional("selection_action", default="keep"): SelectSelector(
                        SelectSelectorConfig(
                            options=["keep", "all", "none"],
                            mode=SelectSelectorMode.DROPDOWN,
                            translation_key="sensor_selection_action",
                        )
                    ),
                    vol.Required(
                        "sensors",
                        default=[
                            sensor_option(key)
                            for key in sensor_options(category).values()
                            if key in chosen_sensors(self._selection_options, category)
                        ],
                    ): SelectSelector(
                        SelectSelectorConfig(
                            options=list(sensor_options(category)),
                            multiple=True,
                            mode=SelectSelectorMode.LIST,
                            translation_key=f"sensors_{category}",
                        )
                    ),
                }
            ),
        )

    async def async_step_finish(self, user_input=None):
        if user_input is not None:
            return await self._finish_sensor_selection()
        categories = categories_to_poll(self._selection_options)
        return self.async_show_form(
            step_id="finish",
            data_schema=vol.Schema({}),
            last_step=True,
            description_placeholders={
                "categories_count": str(len(categories)),
                "sensor_types_count": str(
                    sum(len(chosen_sensors(self._selection_options, key)) for key in categories)
                ),
            },
        )


def _category_step(category):
    async def step(self, user_input=None):
        return await self._async_select_sensor_types(category, user_input)

    return step


for _category in CATEGORIES:
    setattr(SensorSelectionFlow, f"async_step_select_{_category}", _category_step(_category))
