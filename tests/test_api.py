"""Exercise actual HTTP requests with a mocked transport."""

import asyncio
import ssl
from unittest.mock import Mock

import aiohttp
import pytest

from custom_components.keyhelp.api import (
    AccessDenied,
    CertificateError,
    InvalidAuth,
    KeyHelpClient,
    KeyHelpError,
)

BASE = "https://panel.example.com/api/v2/"


async def test_certificate_error(aioclient_mock):
    error = aiohttp.ClientConnectorCertificateError(Mock(), ssl.SSLCertVerificationError())
    aioclient_mock.get(BASE + "server", exc=error)
    async with aioclient_mock.create_session(asyncio.get_running_loop()) as session:
        with pytest.raises(CertificateError):
            await KeyHelpClient(session, "panel.example.com", "SECRET").server()


@pytest.mark.parametrize("payload", [{}, ["invalid"], [{"state": []}]])
async def test_invalid_backups(aioclient_mock, payload):
    aioclient_mock.get(BASE + "backups/operations", json=payload)
    async with aioclient_mock.create_session(asyncio.get_running_loop()) as session:
        with pytest.raises(KeyHelpError):
            await KeyHelpClient(session, "panel.example.com", "SECRET").backups()


async def test_requests(aioclient_mock, server_data, backup_data):
    aioclient_mock.get(BASE + "server", json=server_data)
    aioclient_mock.get(BASE + "backups/operations", json=backup_data)
    async with aioclient_mock.create_session(asyncio.get_running_loop()) as session:
        client = KeyHelpClient(session, "panel.example.com", "SECRET")
        assert await client.server() == server_data
        assert await client.backups() == backup_data
    assert aioclient_mock.mock_calls[0][3]["X-API-Key"] == "SECRET"


@pytest.mark.parametrize(
    ("status", "error"),
    [
        (401, InvalidAuth),
        (403, AccessDenied),
        (500, KeyHelpError),
        (503, KeyHelpError),
        (302, KeyHelpError),
    ],
)
async def test_status(aioclient_mock, status, error, caplog):
    aioclient_mock.get(BASE + "server", status=status, text="PRIVATE SERVER MESSAGE")
    async with aioclient_mock.create_session(asyncio.get_running_loop()) as session:
        with pytest.raises(error):
            await KeyHelpClient(session, "panel.example.com", "SECRET").server()
    assert "SECRET" not in caplog.text
    assert "PRIVATE SERVER MESSAGE" not in caplog.text


@pytest.mark.parametrize("payload", [[], {}, {"error": "denied"}])
async def test_invalid_server(aioclient_mock, payload):
    aioclient_mock.get(BASE + "server", json=payload)
    async with aioclient_mock.create_session(asyncio.get_running_loop()) as session:
        with pytest.raises(KeyHelpError):
            await KeyHelpClient(session, "panel.example.com", "SECRET").server()


async def test_invalid_json(aioclient_mock):
    aioclient_mock.get(
        BASE + "server", text="not json", headers={"Content-Type": "application/json"}
    )
    async with aioclient_mock.create_session(asyncio.get_running_loop()) as session:
        with pytest.raises(KeyHelpError):
            await KeyHelpClient(session, "panel.example.com", "SECRET").server()


@pytest.mark.parametrize("error", [asyncio.TimeoutError(), aiohttp.ClientConnectionError()])
async def test_network(aioclient_mock, error):
    aioclient_mock.get(BASE + "server", exc=error)
    async with aioclient_mock.create_session(asyncio.get_running_loop()) as session:
        with pytest.raises(KeyHelpError):
            await KeyHelpClient(session, "panel.example.com", "SECRET").server()
