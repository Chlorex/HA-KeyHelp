"""Check real HA 2026.12 DeviceInfo APIs independently of older pytest fixtures."""

import unittest
from dataclasses import is_dataclass
from types import SimpleNamespace
from unittest.mock import patch

from homeassistant.helpers.device_registry import DeviceInfo

from custom_components.keyhelp.binary_sensor import DESCRIPTIONS, KeyHelpBinarySensor
from custom_components.keyhelp.sensor import BACKUP_SENSORS, SERVER_SENSORS, KeyHelpSensor


class DeviceInfoCompatibility(unittest.TestCase):
    """Use actual HA entity classes; fail immediately on deprecated API reporting."""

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
