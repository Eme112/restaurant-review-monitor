"""Comprehend: sentiment and key phrases for the English review text. Owned by Sebastian."""

from app.aws_tracker import call_aws

BATCH_SIZE = 25  # maximum documents per Comprehend batch call
MAX_TEXT_BYTES = 4500  # Comprehend allows 5,000 UTF-8 bytes per document
MAX_KEY_PHRASES = 5


def truncate_utf8(text: str, max_bytes: int = MAX_TEXT_BYTES) -> str:
    """Cut text to at most max_bytes UTF-8 bytes without splitting a character."""
    return text.encode("utf-8")[:max_bytes].decode("utf-8", errors="ignore")


def _is_pending(review: dict) -> bool:
    return review.get("text_en") is not None and (review.get("sentiment") is None or review.get("key_phrases") is None)


def _results_by_index(response: dict | None) -> dict[int, dict]:
    """Map Index -> result. A failed call or an ErrorList entry is simply missing."""
    if response is None:
        return {}
    return {result["Index"]: result for result in response.get("ResultList", [])}


def _key_phrases(result: dict) -> list[str]:
    """Top phrases by score, lowercased and deduplicated."""
    phrases = []
    for item in sorted(result.get("KeyPhrases", []), key=lambda p: p.get("Score", 0), reverse=True):
        phrase = item.get("Text", "").strip().lower()
        if phrase and phrase not in phrases:
            phrases.append(phrase)
        if len(phrases) == MAX_KEY_PHRASES:
            break
    return phrases


def _detect(operation: str, batch: list[dict]) -> tuple[dict[int, dict], int]:
    """Run one Comprehend batch operation. Return (results by index, calls made)."""
    if not batch:
        return {}, 0
    texts = [truncate_utf8(review["text_en"]) for review in batch]
    return _results_by_index(call_aws("comprehend", operation, TextList=texts, LanguageCode="en")), 1


def analyze_reviews(reviews: list[dict], max_items: int = 50) -> tuple[list[dict], dict]:
    """Fill sentiment, sentiment_scores and key_phrases for up to max_items pending reviews.

    Pending = has text_en and is missing sentiment or key phrases. Only the missing
    field is requested, so a review is never sent twice for the same operation.
    Reviews are updated in place; fields stay None when Comprehend fails.
    Returns (reviews, stats) with stats keys processed, sentiment_done,
    key_phrases_done, failed and calls.
    """
    pending = [review for review in reviews if _is_pending(review)][:max_items]
    stats = {"processed": len(pending), "sentiment_done": 0, "key_phrases_done": 0, "failed": 0, "calls": 0}

    for start in range(0, len(pending), BATCH_SIZE):
        batch = pending[start : start + BATCH_SIZE]
        need_sentiment = [review for review in batch if review.get("sentiment") is None]
        need_phrases = [review for review in batch if review.get("key_phrases") is None]

        sentiments, calls = _detect("batch_detect_sentiment", need_sentiment)
        stats["calls"] += calls
        for index, review in enumerate(need_sentiment):
            result = sentiments.get(index)
            if result is None:
                continue
            review["sentiment"] = result["Sentiment"]
            review["sentiment_scores"] = {key.lower(): round(value, 3) for key, value in result["SentimentScore"].items()}
            stats["sentiment_done"] += 1

        phrases, calls = _detect("batch_detect_key_phrases", need_phrases)
        stats["calls"] += calls
        for index, review in enumerate(need_phrases):
            result = phrases.get(index)
            if result is None:
                continue
            review["key_phrases"] = _key_phrases(result)
            stats["key_phrases_done"] += 1

        stats["failed"] += sum(1 for review in batch if _is_pending(review))

    return reviews, stats
