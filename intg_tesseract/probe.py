"""Connection probe for Tesseract setup."""

from intg_tesseract.api_client import TesseractApiClient
from intg_tesseract.exceptions import TesseractError


async def probe_tesseract(host: str, port: int) -> str | None:
    """Check that the documented /api/info endpoint responds with a JSON object."""
    client = TesseractApiClient(host, port)
    try:
        response = await client.request("GET", "info")
        if not isinstance(response, dict):
            return "Tesseract returned an unexpected response from /api/info"
        return None
    except (TesseractError, ValueError) as err:
        return str(err)
    finally:
        await client.close()
