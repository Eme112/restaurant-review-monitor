"""Fetch Google Maps reviews with Outscraper and normalize them."""

import hashlib
import os
import re
import time
from datetime import datetime, timezone

import streamlit as st
from outscraper import ApiClient

from app import config, schema, storage
from app.aws_tracker import record_external_call

_ORIGINAL_MARKER = "(Original)"
_TRANSLATED_MARKER = "(Translated by Google)"
_LINE_BREAK = re.compile(r"<br\s*/?>", re.IGNORECASE)


def _original_text(text: str) -> str:
    """Drop Google's translation, if any, and keep the text as the reviewer wrote it."""
    text = _LINE_BREAK.sub("\n", text)
    if _ORIGINAL_MARKER in text:
        text = text.split(_ORIGINAL_MARKER, 1)[1]
    return text.split(_TRANSLATED_MARKER, 1)[0].strip()


def _short_id(value: str) -> str:
    """First 16 hex characters of the SHA-1: stable across fetches, short in Bedrock prompts."""
    return hashlib.sha1(value.encode("utf-8")).hexdigest()[:16]


def _date(item: dict, timestamp: int) -> str:
    try:
        parsed = datetime.strptime(item["review_datetime_utc"], "%m/%d/%Y %H:%M:%S")
    except (KeyError, TypeError, ValueError):
        parsed = datetime.fromtimestamp(timestamp, timezone.utc)
    return parsed.strftime("%Y-%m-%d")


def _normalize(item: dict, restaurant_id: str) -> dict | None:
    """Turn one Outscraper review into a record, or None if it is unusable."""
    text = _original_text(item.get("review_text") or "")
    timestamp = item.get("review_timestamp")
    rating = item.get("review_rating")
    if not text or not timestamp or not rating:
        return None
    # Google's review IDs are ~70 characters long, so they are hashed to the 16-hex format.
    source_id = item.get("review_id") or f"{item.get('autor_id') or item.get('author_id')}|{timestamp}"
    return schema.new_review(
        _short_id(str(source_id)),
        restaurant_id,
        "outscraper",
        _date(item, int(timestamp)),
        int(timestamp),
        int(rating),
        text,
    )


def fetch_reviews(restaurant_id: str, limit: int = 50, only_new: bool = True) -> dict:
    """Fetch the newest reviews and merge them into storage.

    Returns {"fetched": n, "new": m, "error": str | None}.
    """

    def result(fetched: int = 0, new: int = 0, error: str | None = None) -> dict:
        return {"fetched": fetched, "new": new, "error": error}

    if config.USE_MOCK_AWS:
        st.info("Mock mode: sample data is in use, nothing is fetched.")
        return result()

    api_key = os.environ.get("OUTSCRAPER_API_KEY")
    if not api_key:
        return result(error="OUTSCRAPER_API_KEY is not set.")
    stored = storage.load_reviews_or_none(restaurant_id)
    if stored is None:
        return result(error="Could not read the stored reviews, so nothing was fetched.")

    newest = max((r["timestamp"] for r in stored if r["source"] == "outscraper"), default=None)
    start = time.perf_counter()
    try:
        response = ApiClient(api_key=api_key).google_maps_reviews(
            config.RESTAURANTS[restaurant_id]["maps_query"],
            reviews_limit=min(limit, config.MAX_FETCH_PER_CLICK),
            sort="newest",
            cutoff=newest if only_new else None,
            language="en",
        )
    except Exception as error:  # the client raises plain Exception
        record_external_call(
            "outscraper", "google_maps_reviews", (time.perf_counter() - start) * 1000, False, type(error).__name__
        )
        return result(error=f"Outscraper request failed: {error}")
    record_external_call("outscraper", "google_maps_reviews", (time.perf_counter() - start) * 1000, True)

    storage.save_raw_snapshot(restaurant_id, response)
    items = [item for place in response for item in place.get("reviews_data") or []]
    fetched = [r for r in (_normalize(item, restaurant_id) for item in items) if r]

    # Stored records win, so fields filled by later steps are never lost.
    known = {r["review_id"] for r in stored}
    added = {r["review_id"]: r for r in fetched if r["review_id"] not in known}
    if added and not storage.save_reviews(restaurant_id, stored + list(added.values())):
        return result(len(items), 0, "The reviews were fetched but could not be saved.")
    return result(len(items), len(added))
