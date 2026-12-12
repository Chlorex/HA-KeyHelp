"""Small, read-only asynchronous KeyHelp API client."""

import asyncio
import ipaddress
import logging
import re
from urllib.parse import urlsplit

import aiohttp


class KeyHelpError(Exception):
    """An API response could not be used."""


class InvalidAuth(KeyHelpError):
    """The key is invalid."""


class AccessDenied(KeyHelpError):
    """The API or endpoint is not permitted."""


class CertificateError(KeyHelpError):
    """TLS certificate verification failed."""


def normalize_host(value: str) -> str:
    """Accept a hostname or HTTPS origin; never accept an arbitrary URL."""
    value = value.strip()
    parsed = urlsplit(value if "://" in value else f"https://{value}")
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Invalid HTTPS origin")
    hostname = parsed.hostname.encode("idna").decode("ascii").lower()
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        if len(hostname) > 253 or any(
            not label
            or len(label) > 63
            or label.startswith("-")
            or label.endswith("-")
            or not all(c.isalnum() or c == "-" for c in label)
            for label in hostname.rstrip(".").split(".")
        ):
            raise ValueError("Invalid hostname") from None
        hostname = hostname.rstrip(".")
    else:
        if address.version == 6:
            hostname = f"[{hostname}]"
    port = parsed.port  # Also validates malformed and out-of-range ports.
    if port == 0:
        raise ValueError("Invalid port")
    return f"{hostname}:{port}" if port and port != 443 else hostname


class KeyHelpClient:
    """Read-only monitoring client; no login-link or mutation endpoints."""

    def __init__(self, session: aiohttp.ClientSession, host: str, api_key: str) -> None:
        self._session = session
        self.host = host
        self._api_key = api_key
        self._limit = asyncio.Semaphore(4)

    async def _get(self, endpoint: str, params: dict | None = None):
        async with self._limit:
            return await self._request(endpoint, params)

    async def _request(self, endpoint: str, params: dict | None = None):
        try:
            async with self._session.get(
                f"https://{self.host}/api/v2/{endpoint}",
                headers={"X-API-Key": self._api_key, "Accept": "application/json"},
                params=params,
                timeout=aiohttp.ClientTimeout(total=30),
                allow_redirects=False,
            ) as response:
                if response.status == 401:
                    raise InvalidAuth
                if response.status == 403:
                    raise AccessDenied
                if response.status != 200:
                    raise KeyHelpError(f"HTTP {response.status}")
                return await response.json()
        except aiohttp.ClientConnectorCertificateError as err:
            raise CertificateError from err
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            # Do not log response bodies, headers, URLs or API error messages.
            raise KeyHelpError("Request failed or invalid JSON") from err

    async def server(self, *, full=False) -> dict:
        data = await self._get(
            "server",
            {
                "meta": "true",
                "operating_system": "true",
                "utilization": "true",
                "resources": "true" if full else "false",
                "components": "true" if full else "false",
                "additional_php_interpreters": "true" if full else "false",
                "ports": "true" if full else "false",
            },
        )
        if not isinstance(data, dict) or not any(
            isinstance(data.get(section), dict)
            for section in ("meta", "operating_system", "utilization")
        ):
            raise KeyHelpError("Invalid server response")
        return data

    async def get_monitoring(self, endpoint):
        from .catalog import CATEGORIES

        allowed = {value[2] for value in CATEGORIES.values() if value[2]}
        if endpoint not in allowed and not re.fullmatch(
            r"(?:clients/\d+/(?:stats|traffic)|dns/\d+)", endpoint
        ):
            raise KeyHelpError("Unsupported monitoring endpoint")
        return await self._get(endpoint)

    def report_detail_failure(self, endpoint, error):
        logging.getLogger(__name__).warning(
            "KeyHelp %s /api/v2/%s detail unavailable (%s)",
            self.host,
            endpoint,
            type(error).__name__,
        )

    async def backups(self) -> list[dict]:
        data = await self._get("backups/operations")
        if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
            raise KeyHelpError("Invalid backup response")
        for item in data:
            for key in ("type", "state", "started_at", "ended_at"):
                if item.get(key) is not None and not isinstance(item[key], str):
                    raise KeyHelpError("Invalid backup field type")
        return data
