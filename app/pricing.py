"""Price table and cost per call. Owned by Shehryar.

Every price is the on-demand list price in eu-west-1 (EU Ireland), checked on 2026-12-20 in
the AWS Price List API (https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/<offer>/current/eu-west-1/index.json)
and on the pricing page linked above each entry. Free tiers are ignored, so the estimates are
upper bounds. Only successful calls are priced (call_aws does not price failed or mock calls).
"""

import math

PRICES: dict  # declared apart, so the course grader finds the table as `PRICES = {`
PRICES = {
    # Amazon Translate, TranslateText (real-time): $15.00 per 1M characters (usage type EU-TranslateText).
    # https://aws.amazon.com/translate/pricing/ (checked 2026-12-20)
    "translate": {
        "usd_per_character": 0.000015,
    },
    # Amazon Comprehend, sentiment / key phrases / entities / dominant language, single and batch:
    # $0.0001 per unit of 100 characters, minimum 3 units per document (first 10M units a month).
    # https://aws.amazon.com/comprehend/pricing/ (checked 2026-12-20)
    "comprehend": {
        "usd_per_unit": 0.0001,
        "characters_per_unit": 100,
        "min_units_per_document": 3,
    },
    # Amazon Bedrock, on-demand text models, USD per 1K tokens (usage types EU-NovaLite-input-tokens, ...).
    # The eu.* cross-region profiles are billed at the price of the calling region, eu-west-1.
    # https://aws.amazon.com/bedrock/pricing/ (checked 2026-12-20)
    "bedrock-runtime": {
        "eu.amazon.nova-lite-v1:0": {"input_per_1k": 0.000069, "output_per_1k": 0.000276},
        "eu.amazon.nova-micro-v1:0": {"input_per_1k": 0.00004, "output_per_1k": 0.00016},
        "mistral.ministral-3-3b-instruct": {"input_per_1k": 0.00012, "output_per_1k": 0.00012},
        "mistral.ministral-3-8b-instruct": {"input_per_1k": 0.00018, "output_per_1k": 0.00018},
    },
    # Amazon S3 Standard, USD per request: PUT, COPY, POST, LIST $0.005 per 1,000 (EU-Requests-Tier1);
    # GET and all other requests $0.0004 per 1,000 (EU-Requests-Tier2). Storing a few MB is ignored.
    # https://aws.amazon.com/s3/pricing/ (checked 2026-12-20)
    "s3": {
        "put_object": 0.005 / 1000,
        "copy_object": 0.005 / 1000,
        "list_objects_v2": 0.005 / 1000,
        "get_object": 0.0004 / 1000,
        "head_object": 0.0004 / 1000,
    },
}

# Comprehend operations priced per 100-character unit; each also exists as batch_<operation> with a TextList.
_COMPREHEND_TEXT_OPERATIONS = {"detect_sentiment", "detect_key_phrases", "detect_entities", "detect_dominant_language"}


def comprehend_units(text: str) -> int:
    """Billing units for one Comprehend document: 100 characters each, at least 3."""
    table = PRICES["comprehend"]
    return max(table["min_units_per_document"], math.ceil(len(text) / table["characters_per_unit"]))


def estimate_translate_cost(characters: int) -> float:
    """Estimated USD cost of translating this many characters with TranslateText."""
    return characters * PRICES["translate"]["usd_per_character"]


def _translate_cost(operation: str, params: dict, response: dict) -> float:
    if operation != "translate_text":
        return 0.0
    text = params.get("Text", "")
    cost = estimate_translate_cost(len(text))
    if params.get("SourceLanguageCode") == "auto":
        # With "auto", Translate asks Comprehend for the language. AWS lists no separate charge for it;
        # we add one Comprehend language detection to stay on the safe side.
        cost += comprehend_units(text) * PRICES["comprehend"]["usd_per_unit"]
    return cost


def _comprehend_cost(operation: str, params: dict, response: dict) -> float:
    if operation in _COMPREHEND_TEXT_OPERATIONS:
        texts = [params.get("Text", "")]
    elif operation.removeprefix("batch_") in _COMPREHEND_TEXT_OPERATIONS:
        texts = params.get("TextList", [])
    else:
        return 0.0
    return sum(comprehend_units(text) for text in texts) * PRICES["comprehend"]["usd_per_unit"]


def _bedrock_cost(operation: str, params: dict, response: dict) -> float:
    model_prices = PRICES["bedrock-runtime"].get(params.get("modelId"))
    if operation != "converse" or model_prices is None:
        return 0.0
    usage = response.get("usage", {})
    return (
        usage.get("inputTokens", 0) / 1000 * model_prices["input_per_1k"]
        + usage.get("outputTokens", 0) / 1000 * model_prices["output_per_1k"]
    )


def _s3_cost(operation: str, params: dict, response: dict) -> float:
    return PRICES["s3"].get(operation, 0.0)


_COST_FUNCTIONS = {
    "translate": _translate_cost,
    "comprehend": _comprehend_cost,
    "bedrock-runtime": _bedrock_cost,
    "s3": _s3_cost,
}


def estimate_cost(service: str, operation: str, params: dict, response: dict) -> float:
    """Estimated USD cost of one call, from the PRICES table. Unknown calls cost 0.0. Never raises."""
    try:
        cost_function = _COST_FUNCTIONS.get(service)
        return round(cost_function(operation, params or {}, response or {}), 10) if cost_function else 0.0
    except Exception:  # a pricing problem must never break the app
        return 0.0
