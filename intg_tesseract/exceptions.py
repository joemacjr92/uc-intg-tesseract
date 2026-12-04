"""Transport exceptions for the Tesseract integration."""


class TesseractError(Exception):
    """Base integration exception."""


class TesseractConnectionError(TesseractError):
    """The Tesseract API could not be reached."""


class TesseractResponseError(TesseractError):
    """The Tesseract API returned an unsuccessful or invalid response."""
