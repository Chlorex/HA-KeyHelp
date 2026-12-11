"""Check selection semantics, unknown values and sensitive-data minimization."""

import pytest

from custom_components.keyhelp.api import normalize_host
from custom_components.keyhelp.models import summarize_backups, timestamp, uptime_seconds


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (" PANEL.Example.COM ", "panel.example.com"),
        ("https://panel.example.com/", "panel.example.com"),
        ("https://panel.example.com:8443", "panel.example.com:8443"),
        ("https://panel.example.com:443", "panel.example.com"),
        ("https://[::1]:8443", "[::1]:8443"),
    ],
)
def test_host(value, expected):
    assert normalize_host(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "",
        "http://example.com",
        "https://user:pass@example.com",
        "example.com/api",
        "example.com?key=x",
        "example.com#x",
        "bad host",
        "example.com:99999",
        "https://-bad.com",
    ],
)
def test_invalid_host(value):
    with pytest.raises(ValueError):
        normalize_host(value)


def test_backup_selection(backup_data):
    result = summarize_backups(list(reversed(backup_data)))
    assert result["3"]["running"] == 1
    assert result["3"]["state"] == "processing"
    assert result["3"]["problem"] is True
    assert result["3"]["last_success"] == timestamp("2026-12-01T09:10:00Z")
    assert result["7"]["state"] is None
    assert result["7"]["problem"] is None
    assert "PRIVATE DATA" not in str(result)


def test_success_resets_problem(backup_data):
    backup_data.append(
        {
            "id_repository": 3,
            "type": "backup",
            "state": "finished",
            "started_at": "2026-12-04T10:00:00Z",
            "ended_at": "2026-12-04T10:10:00Z",
        }
    )
    assert summarize_backups(backup_data)["3"]["problem"] is False


def test_unknown_completed_state_is_not_success(backup_data):
    backup_data.append(
        {
            "id_repository": 3,
            "type": "backup",
            "state": "future",
            "started_at": "2026-12-04T10:00:00Z",
            "ended_at": "2026-12-04T10:10:00Z",
        }
    )
    assert summarize_backups(backup_data)["3"]["problem"] is None


def test_empty_unknown_and_missing_dates():
    assert summarize_backups([]) == {}
    data = summarize_backups(
        [
            {
                "id_repository": 1,
                "type": "backup",
                "state": "future",
                "started_at": "2026-12-01T00:00:00Z",
            },
            {"id_repository": 2, "type": "backup", "state": "finished", "ended_at": "invalid"},
            {"id_repository": None, "type": "backup"},
        ]
    )
    assert data["1"]["state"] == "future"
    assert data["1"]["last_success"] is None
    assert data["1"]["problem"] is None
    assert data["2"]["last_success"] is None
    assert timestamp("2026-12-01T00:00:00") is None


def test_uptime(server_data):
    assert uptime_seconds(server_data) == 93784
    assert uptime_seconds({}) is None
    assert uptime_seconds({"meta": {"uptime": {"days": "bad"}}}) is None
