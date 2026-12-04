"""Unfolded Circle setup flow for Tesseract VP."""

import logging
from typing import Any

from ucapi import RequestUserInput
from ucapi_framework import BaseSetupFlow

from intg_tesseract.config import DEFAULT_PORT, TesseractConfig
from intg_tesseract.probe import probe_tesseract

_LOG = logging.getLogger(__name__)
DEFAULT_NAME = "Tesseract VP"


class TesseractSetupFlow(BaseSetupFlow[TesseractConfig]):
    """Configure and validate a Tesseract VP connection."""

    def _existing_config(self) -> TesseractConfig | None:
        if self._add_mode:
            return None
        return self.selected_config_entry

    def _build_form(
        self, name: str, host: str, port: int | str = DEFAULT_PORT, error: str | None = None
    ) -> RequestUserInput:
        settings: list[dict[str, Any]] = []
        if error:
            settings.append({
                "id": "error",
                "label": {"en": "Error"},
                "field": {"label": {"value": {"en": error}}},
            })
        settings.extend([
            {"id": "name", "label": {"en": "Device Name"}, "field": {"text": {"value": name}}},
            {"id": "host", "label": {"en": "IP Address or Hostname"}, "field": {"text": {"value": host}}},
            {"id": "port", "label": {"en": "HTTP Port"}, "field": {"text": {"value": str(port)}}},
        ])
        return RequestUserInput({"en": "Tesseract VP Setup"}, settings)

    def get_manual_entry_form(self) -> RequestUserInput:
        existing = self._existing_config()
        if existing:
            return self._build_form(existing.name, existing.host, existing.port)
        return self._build_form(DEFAULT_NAME, "", DEFAULT_PORT)

    async def query_device(self, input_values: dict[str, Any]) -> TesseractConfig | RequestUserInput:
        host = (input_values.get("host") or "").strip()
        name = (input_values.get("name") or "").strip() or DEFAULT_NAME
        raw_port = input_values.get("port", DEFAULT_PORT)

        if not host:
            return self._build_form(name, host, DEFAULT_PORT, "IP address or hostname is required.")

        try:
            if isinstance(raw_port, bool):
                raise ValueError
            port = int(raw_port)
            if isinstance(raw_port, float) and raw_port != port:
                raise ValueError
            if isinstance(raw_port, str) and raw_port.strip() != str(port):
                raise ValueError
            if not 1 <= port <= 65535:
                raise ValueError
        except (TypeError, ValueError, OverflowError):
            display_port = raw_port if isinstance(raw_port, str) else DEFAULT_PORT
            return self._build_form(name, host, display_port, "Port must be a whole number between 1 and 65535.")

        _LOG.info("Testing Tesseract VP at %s:%d", host, port)
        error = await probe_tesseract(host, port)
        if error:
            return self._build_form(name, host, port, f"{error}. Check the address and try again.")

        existing = self._existing_config()
        identifier = existing.identifier if existing else f"tesseract_{host.replace('.', '_').replace(':', '_')}"
        return TesseractConfig(identifier=identifier, name=name, host=host, port=port)
