"""Check real HA 2026.12 DeviceInfo APIs independently of older pytest fixtures."""

import asyncio
import json
import unittest
from dataclasses import is_dataclass
from types import SimpleNamespace
from unittest.mock import patch

from homeassistant.helpers.data_entry_flow import FlowManagerIndexView
from homeassistant.helpers.device_registry import DeviceInfo

from custom_components.keyhelp.binary_sensor import DESCRIPTIONS, KeyHelpBinarySensor
from custom_components.keyhelp.config_flow import KeyHelpOptionsFlow
from custom_components.keyhelp.monitor_entity import MonitorBinarySensor, MonitorSensor
from custom_components.keyhelp.sensor import BACKUP_SENSORS, SERVER_SENSORS, KeyHelpSensor


class DeviceInfoCompatibility(unittest.TestCase):
    """Use actual HA entity classes; fail immediately on deprecated API reporting."""

    def test_category_entities(self):
        entry = SimpleNamespace(
            data={"host": "panel.example.com"},
            runtime_data=SimpleNamespace(server_device_id="parent-device-id"),
        )
        coordinator = SimpleNamespace(
            data={"1": {"size": 1000, "catch_all": True}}, last_update_success=True
        )
        sensor = MonitorSensor(
            coordinator, entry, "emails", "1", "size", {"type": "integer", "unit": "B"}
        )
        binary = MonitorBinarySensor(
            coordinator, entry, "emails", "1", "catch_all", {"type": "boolean"}
        )
        self.assertEqual(sensor.device_info.via_device_id, "parent-device-id")
        self.assertEqual(sensor.native_value, 1000)
        self.assertTrue(binary.is_on)

    def test_options_form_serialization(self):
        async def open_options():
            with patch.object(
                KeyHelpOptionsFlow,
                "config_entry",
                new=property(
                    lambda self: SimpleNamespace(options={"scan_interval": 5, "ip_version": "ipv6"})
                ),
            ):
                return await KeyHelpOptionsFlow().async_step_init()

        result = asyncio.run(open_options())
        payload = FlowManagerIndexView(None)._prepare_result_json(result)
        json.dumps(payload)
        fields = {field["name"]: field for field in payload["data_schema"]}
        self.assertEqual(fields["scan_interval"]["selector"]["number"]["max"], 60)
        self.assertEqual(fields["ip_version"]["default"], "ipv6")

    def test_sensor_selection_serialization(self):
        async def open_selection():
            flow = KeyHelpOptionsFlow()
            flow._selection_options = {"categories": ["domains"]}
            menu = await flow.async_step_sensor_categories()
            form = await flow.async_step_select_domains()
            return menu, form

        menu, form = asyncio.run(open_selection())
        view = FlowManagerIndexView(None)
        json.dumps(view._prepare_result_json(menu))
        payload = view._prepare_result_json(form)
        json.dumps(payload)
        self.assertEqual(menu["menu_options"], ["select_domains", "finish"])
        fields = {field["name"]: field for field in payload["data_schema"]}
        self.assertIn("sensor_domain", fields["sensors"]["default"])
        self.assertTrue(fields["sensors"]["selector"]["select"]["multiple"])
        self.assertEqual(
            fields["selection_action"]["selector"]["select"]["options"], ["keep", "all", "none"]
        )
        self.assertEqual(fields["selection_action"]["default"], "keep")

    def test_save_form_serialization(self):
        async def open_save():
            flow = KeyHelpOptionsFlow()
            flow._selection_options = {
                "categories": ["domains", "emails"],
                "sensor_types": {"domains": ["domain"], "emails": []},
            }
            return await flow.async_step_finish()

        result = asyncio.run(open_save())
        payload = FlowManagerIndexView(None)._prepare_result_json(result)
        json.dumps(payload)
        self.assertEqual(payload["type"], "form")
        self.assertTrue(payload["last_step"])
        self.assertEqual(payload["data_schema"], [])
        self.assertEqual(
            payload["description_placeholders"],
            {"categories_count": "1", "sensor_types_count": "1"},
        )

    def test_device_info(self):
        self.assertTrue(is_dataclass(DeviceInfo))
        coordinator = SimpleNamespace(data={}, last_update_success=True)
        entry = SimpleNamespace(
            data={"host": "panel.example.com"},
            runtime_data=SimpleNamespace(server_device_id="parent-device-id"),
        )
        with (
            patch(
                "homeassistant.helpers.device_registry._report_deprecated_mapping_use",
                side_effect=AssertionError("Deprecated mapping API used"),
            ),
            patch(
                "homeassistant.helpers.device_registry.report_usage",
                side_effect=AssertionError("Deprecated registry API used"),
            ),
        ):
            server = KeyHelpSensor(coordinator, entry, SERVER_SENSORS[0])
            backup = KeyHelpSensor(coordinator, entry, BACKUP_SENSORS[0], "3")
            problem = KeyHelpBinarySensor(coordinator, entry, DESCRIPTIONS[0], "3")
            self.assertEqual(server.device_info.name, "KeyHelp panel.example.com")
            self.assertNotIn("via_device_id", server.device_info.as_dict())
            self.assertEqual(backup.device_info.via_device_id, "parent-device-id")
            self.assertEqual(problem.device_info.via_device_id, "parent-device-id")
            self.assertEqual(
                backup.device_info.identifiers, {("keyhelp", "panel.example.com_repository_3")}
            )


if __name__ == "__main__":
    unittest.main()
