"""Check app/pricing.py against costs worked out by hand. No AWS calls, no cost.

Run: uv run python scripts/shehryar_check_pricing.py
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.pricing import estimate_cost  # noqa: E402

NOVA_LITE = "eu.amazon.nova-lite-v1:0"

# (description, service, operation, params, response, cost worked out by hand)
EXAMPLES = [
    (
        "Translate 1,000 characters, source language given: 1,000 x $0.000015",
        "translate", "translate_text", {"Text": "a" * 1000, "SourceLanguageCode": "de"}, {},
        0.015,
    ),
    (
        "Translate 1,000 characters with 'auto': $0.015 + 10 Comprehend units x $0.0001",
        "translate", "translate_text", {"Text": "a" * 1000, "SourceLanguageCode": "auto"}, {},
        0.016,
    ),
    (
        "Comprehend sentiment, one 250-character text: minimum 3 units x $0.0001",
        "comprehend", "detect_sentiment", {"Text": "a" * 250}, {},
        0.0003,
    ),
    (
        "Comprehend batch sentiment, 25 texts of 450 characters: 25 x 5 units x $0.0001",
        "comprehend", "batch_detect_sentiment", {"TextList": ["a" * 450] * 25}, {},
        0.0125,
    ),
    (
        "Bedrock Nova Lite, 1,000 in / 300 out: 1 x $0.000069 + 0.3 x $0.000276",
        "bedrock-runtime", "converse", {"modelId": NOVA_LITE}, {"usage": {"inputTokens": 1000, "outputTokens": 300}},
        0.0001518,
    ),
    ("S3 put_object: $0.005 / 1,000", "s3", "put_object", {}, {}, 0.000005),
    ("S3 get_object: $0.0004 / 1,000", "s3", "get_object", {}, {}, 0.0000004),
    ("Unknown operation costs nothing", "rekognition", "detect_labels", {}, {}, 0.0),
    ("Broken input never raises", "bedrock-runtime", "converse", {"modelId": NOVA_LITE}, {"usage": "oops"}, 0.0),
]  # fmt: skip


def main() -> None:
    """Print every example and stop with an error if one differs from the hand calculation."""
    failures = 0
    for description, service, operation, params, response, expected in EXAMPLES:
        got = estimate_cost(service, operation, params, response)
        ok = math.isclose(got, expected, rel_tol=1e-9, abs_tol=1e-12)
        failures += not ok
        print(f"{'OK  ' if ok else 'FAIL'} ${got:.7f} (expected ${expected:.7f})  {description}")
    if failures:
        sys.exit(f"{failures} example(s) failed")
    print("All pricing examples match the hand calculation.")


if __name__ == "__main__":
    main()
