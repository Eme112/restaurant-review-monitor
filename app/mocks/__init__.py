"""Merges the per-service mock dicts into MOCKS[(service, operation)]."""

from collections.abc import Callable

from app.mocks.bedrock_mocks import BEDROCK_MOCKS
from app.mocks.comprehend_mocks import COMPREHEND_MOCKS
from app.mocks.translate_mocks import TRANSLATE_MOCKS

MOCKS: dict[tuple[str, str], Callable[[dict], dict]] = TRANSLATE_MOCKS | COMPREHEND_MOCKS | BEDROCK_MOCKS
