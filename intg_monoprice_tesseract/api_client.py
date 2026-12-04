"""Shared, serialized HTTP transport for the Tesseract API."""

import asyncio
import json
from collections.abc import Mapping
from typing import Any

import aiohttp

from intg_monoprice_tesseract.exceptions import (
    TesseractConnectionError,
    TesseractResponseError,
)


class TesseractApiClient:
    """Own one HTTP session and serialize all requests to the processor."""

    def __init__(self, host: str, port: int = 8090, timeout: float = 10.0) -> None:
        if not host or not host.strip():
            raise ValueError("Tesseract host must not be empty")
        if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
            raise ValueError("Tesseract port must be an integer between 1 and 65535")
        if timeout <= 0:
            raise ValueError("HTTP timeout must be greater than zero")

        self._base_url = f"http://{host.strip()}:{port}/api/"
        self._timeout = aiohttp.ClientTimeout(total=timeout)
        self._session: aiohttp.ClientSession | None = None
        self._request_lock = asyncio.Lock()

    @property
    def base_url(self) -> str:
        """Return the API base URL without exposing the session."""
        return self._base_url

    async def _open_unlocked(self) -> None:
        """Create the shared HTTP session; caller must hold the request lock."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(timeout=self._timeout)

    async def open(self) -> None:
        """Create the shared HTTP session if it is not already open."""
        async with self._request_lock:
            await self._open_unlocked()

    async def close(self) -> None:
        """Close the shared HTTP session after any active request finishes."""
        async with self._request_lock:
            if self._session is not None and not self._session.closed:
                await self._session.close()
            self._session = None

    async def request(
        self,
        method: str,
        path: str,
        params: Mapping[str, str | int | float] | None = None,
        data: Mapping[str, str | int | float] | str | bytes | None = None,
    ) -> Any:
        """Send one serialized request and return decoded JSON.

        Paths are relative to the documented /api/ base path (for example,
        "info"). This method deliberately does not interpret endpoint schemas.
        """
        normalized_method = method.upper()
        if normalized_method not in {"GET", "POST"}:
            raise ValueError("Only GET and POST are supported by this API client")
        if not isinstance(path, str) or not path.strip():
            raise ValueError("API path must not be empty")
        if path.startswith("/") or "://" in path or ".." in path.split("/"):
            raise ValueError("API path must be relative to the API base path")

        url = self._base_url + path

        async with self._request_lock:
            await self._open_unlocked()
            assert self._session is not None
            try:
                async with self._session.request(
                    normalized_method,
                    url,
                    params=params,
                    data=data if normalized_method == "POST" else None,
                ) as response:
                    body = await response.text()
                    if response.status < 200 or response.status >= 300:
                        raise TesseractResponseError(
                            f"Tesseract API returned HTTP {response.status}: {body[:500]}"
                        )
                    if not body.strip():
                        return None
                    try:
                        return json.loads(body)
                    except json.JSONDecodeError as err:
                        raise TesseractResponseError(
                            f"Tesseract API returned a non-JSON response: {body[:200]}"
                        ) from err
            except asyncio.TimeoutError as err:
                raise TesseractConnectionError("Timed out communicating with Tesseract") from err
            except aiohttp.ClientError as err:
                raise TesseractConnectionError(f"Unable to communicate with Tesseract: {err}") from err

    async def __aenter__(self) -> "TesseractApiClient":
        await self.open()
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()
