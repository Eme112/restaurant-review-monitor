"""Mock AWS responses for Comprehend. Owned by Sebastian.

Deterministic keyword rules, shaped like the real batch API responses.
In mock mode text_en may still hold the original text, so a few German,
Italian, Spanish and French keywords are included as well.
"""

import re
from collections.abc import Callable
from uuid import uuid4

_NEGATIVE = re.compile(
    r"\b(slow|rude|expensive|overpriced|pricey|dirty|sticky|greasy|crowded|noisy|lukewarm|wait|waited|waiting"
    r"|unfreundlich|teuer|lauwarm|gestresst|gewartet|lento|alti|rumoroso|salato|cher|bruyante|expéditif)\b",
    re.IGNORECASE,
)
_POSITIVE = re.compile(
    r"\b(delicious|great|friendly|excellent|outstanding|best|lovely|spotless|elegant|generous|crispy|quick"
    r"|wunderbare?|hervorragender?|sauber|knusprig|aufmerksamer?|deliciosa|riquísimo|impecable|eccellente|buono"
    r"|cortese|délicieux|savoureux|chaleureux)\b",
    re.IGNORECASE,
)
_CLAUSE_SPLIT = re.compile(r"[.,;:!?]+|\s+(?:and|but|although|aber|und|ma|e|pero|y|mais|et)\s+", re.IGNORECASE)


def _metadata() -> dict:
    return {"RequestId": f"mock-{uuid4()}", "HTTPStatusCode": 200}


def _sentiment(text: str) -> tuple[str, dict]:
    """Pick a sentiment and scores from keyword hits."""
    negative = len(_NEGATIVE.findall(text))
    positive = len(_POSITIVE.findall(text))
    strength = round(min(0.95, 0.6 + 0.1 * max(negative, positive)), 3)
    rest = round((1 - strength) / 3, 3)
    strength = round(1 - 3 * rest, 3)  # the four scores add up to 1
    if negative and positive:
        label, scores = "MIXED", {"Positive": rest, "Negative": rest, "Neutral": rest, "Mixed": strength}
    elif negative:
        label, scores = "NEGATIVE", {"Positive": rest, "Negative": strength, "Neutral": rest, "Mixed": rest}
    elif positive:
        label, scores = "POSITIVE", {"Positive": strength, "Negative": rest, "Neutral": rest, "Mixed": rest}
    else:
        label, scores = "NEUTRAL", {"Positive": rest, "Negative": rest, "Neutral": strength, "Mixed": rest}
    return label, scores


def _key_phrases(text: str) -> list[dict]:
    """Return 2-3 short word groups (first words of the first clauses)."""
    phrases = []
    for clause in _CLAUSE_SPLIT.split(text):
        words = clause.split()
        if len(words) < 2:
            continue
        phrase = " ".join(words[:3])
        begin = text.find(phrase)
        phrases.append({"Score": 0.99, "Text": phrase, "BeginOffset": begin, "EndOffset": begin + len(phrase)})
        if len(phrases) == 3:
            break
    return phrases


def _batch_detect_sentiment(params: dict) -> dict:
    results = []
    for index, text in enumerate(params.get("TextList", [])):
        label, scores = _sentiment(text)
        results.append({"Index": index, "Sentiment": label, "SentimentScore": scores})
    return {"ResultList": results, "ErrorList": [], "ResponseMetadata": _metadata()}


def _batch_detect_key_phrases(params: dict) -> dict:
    results = [{"Index": i, "KeyPhrases": _key_phrases(text)} for i, text in enumerate(params.get("TextList", []))]
    return {"ResultList": results, "ErrorList": [], "ResponseMetadata": _metadata()}


COMPREHEND_MOCKS: dict[tuple[str, str], Callable[[dict], dict]] = {
    ("comprehend", "batch_detect_sentiment"): _batch_detect_sentiment,
    ("comprehend", "batch_detect_key_phrases"): _batch_detect_key_phrases,
}
