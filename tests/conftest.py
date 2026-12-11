"""Fixtures using synthetic, non-sensitive API data."""

import pytest


@pytest.fixture(autouse=True)
def custom_integrations(enable_custom_integrations):
    """Allow loading this custom integration."""


@pytest.fixture
def server_data():
    return {
        "meta": {
            "hostname": "panel.example.com",
            "panel_version": "25.2",
            "api_version": "2.15",
            "uptime": {"days": 1, "hours": 2, "minutes": 3, "seconds": 4},
        },
        "operating_system": {"label": "Debian 12"},
        "utilization": {
            "load": {"percent": 23.5},
            "memory": {"percent": 40, "used": 400, "total": 1000},
            "disk_space": {"percent": 25, "used": 250, "total": 1000},
        },
    }


@pytest.fixture
def backup_data():
    return [
        {
            "id_repository": 3,
            "type": "backup",
            "state": "finished",
            "started_at": "2026-12-01T10:00:00+01:00",
            "ended_at": "2026-12-01T10:10:00+01:00",
        },
        {
            "id_repository": 3,
            "type": "backup",
            "state": "finished_unclean",
            "started_at": "2026-12-02T10:00:00+01:00",
            "ended_at": "2026-12-02T10:10:00+01:00",
            "messages": "PRIVATE DATA",
        },
        {
            "id_repository": 3,
            "type": "backup",
            "state": "processing",
            "started_at": "2026-12-03T10:00:00+01:00",
        },
        {"id_repository": 7, "type": "check", "state": "finished"},
    ]
