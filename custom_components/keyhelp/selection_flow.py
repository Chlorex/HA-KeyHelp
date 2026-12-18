"""Edit all category selections in one form with a native Save button."""

import voluptuous as vol
from homeassistant.data_entry_flow import section
from homeassistant.helpers.selector import SelectSelector, SelectSelectorConfig, SelectSelectorMode

from .catalog import CATEGORIES, CONF_CATEGORIES
from .sensor_selection import CONF_SENSOR_TYPES, chosen_sensors, sensor_option, sensor_options


class SensorSelectionFlow:
    """Keep edits in the form until its Save button is submitted."""

    async def async_step_sensor_categories(self, user_input=None):
        categories = [
            key for key in CATEGORIES if key in self._selection_options.get(CONF_CATEGORIES, [])
        ]
        if user_input is not None:
            selections = dict(self._selection_options.get(CONF_SENSOR_TYPES, {}))
            for category in categories:
                if category not in user_input:
                    continue
                values = user_input[category]
                options = sensor_options(category)
                action = values.get("selection_action", "keep")
                if action == "all":
                    selections[category] = list(options.values())
                elif action == "none":
                    selections[category] = []
                elif "sensors" in values:
                    selections[category] = [options[key] for key in values["sensors"]]
            self._selection_options[CONF_SENSOR_TYPES] = selections
            return await self._finish_sensor_selection()
        return self.async_show_form(
            step_id="sensor_categories",
            data_schema=vol.Schema(
                {
                    vol.Optional(category): section(
                        vol.Schema(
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
                        {"collapsed": True},
                    )
                    for category in categories
                }
            ),
            last_step=True,
        )
