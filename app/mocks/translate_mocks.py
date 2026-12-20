"""Mock AWS responses for Translate. Owned by Shehryar.

Shaped like the real TranslateText response, so the app runs without AWS and at no cost.
"""

from collections.abc import Callable
from uuid import uuid4


def mock_translate_text(params: dict) -> dict:
    """Return the input text marked as a mock translation."""
    return {
        "TranslatedText": "[MOCK EN] " + params["Text"],
        "SourceLanguageCode": params.get("SourceLanguageCode", "auto"),
        "TargetLanguageCode": "en",
        "ResponseMetadata": {"RequestId": f"mock-{uuid4()}", "HTTPStatusCode": 200},
    }


TRANSLATE_MOCKS: dict[tuple[str, str], Callable[[dict], dict]] = {
    ("translate", "translate_text"): mock_translate_text,
}
