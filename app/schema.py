"""The review record: the data contract between the three parts of the app."""

TOPICS = ["food", "service", "price", "wait_time", "ambience", "cleanliness"]
SENTIMENTS = ["POSITIVE", "NEGATIVE", "NEUTRAL", "MIXED"]
TOPIC_SENTIMENTS = ["positive", "negative", "neutral"]
SOURCES = ["outscraper", "sample"]
SCORE_KEYS = {"positive", "negative", "neutral", "mixed"}

_BASE_FIELDS = {
    "review_id": str,
    "restaurant_id": str,
    "source": str,
    "date": str,
    "timestamp": int,
    "rating": int,
    "text_original": str,
}
_ENRICHMENT_FIELDS = {
    "language": str,
    "text_en": str,
    "sentiment": str,
    "sentiment_scores": dict,
    "key_phrases": list,
    "topics": list,
}


def new_review(
    review_id: str, restaurant_id: str, source: str, date: str, timestamp: int, rating: int, text_original: str
) -> dict:
    """Return a review record with all enrichment fields set to None."""
    record = {
        "review_id": review_id,
        "restaurant_id": restaurant_id,
        "source": source,
        "date": date,
        "timestamp": timestamp,
        "rating": rating,
        "text_original": text_original,
    }
    record.update(dict.fromkeys(_ENRICHMENT_FIELDS))
    return record


def validate_review(record: dict) -> list[str]:
    """Return a list of problems with a record. An empty list means it is valid."""
    problems = []
    for field, expected in (_BASE_FIELDS | _ENRICHMENT_FIELDS).items():
        if field not in record:
            problems.append(f"missing field: {field}")
            continue
        value = record[field]
        if value is None and field in _ENRICHMENT_FIELDS:
            continue
        if not isinstance(value, expected) or isinstance(value, bool):
            problems.append(f"wrong type for {field}: {type(value).__name__}")
    if problems:
        return problems

    if record["source"] not in SOURCES:
        problems.append(f"unknown source: {record['source']}")
    if not 1 <= record["rating"] <= 5:
        problems.append(f"rating out of range: {record['rating']}")
    if record["sentiment"] is not None and record["sentiment"] not in SENTIMENTS:
        problems.append(f"unknown sentiment: {record['sentiment']}")
    scores = record["sentiment_scores"]
    if scores is not None and set(scores) != SCORE_KEYS:
        problems.append("sentiment_scores must have positive, negative, neutral, mixed")
    for item in record["topics"] or []:
        if not isinstance(item, dict):
            problems.append("each topic must be a dict")
            continue
        if item.get("topic") not in TOPICS:
            problems.append(f"unknown topic: {item.get('topic')}")
        if item.get("sentiment") not in TOPIC_SENTIMENTS:
            problems.append(f"unknown topic sentiment: {item.get('sentiment')}")
    return problems
