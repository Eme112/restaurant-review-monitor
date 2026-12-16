"""Load and save reviews and reports: S3, or .local_data/ in mock mode.

A missing S3 key is normal: get_object is called with quiet_errors={"NoSuchKey"},
so no error is shown and no extra list_objects_v2 call is needed.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

from app import config
from app.aws_tracker import call_aws

_ROOT = Path(__file__).resolve().parent.parent
_LOCAL_DIR = _ROOT / ".local_data"
_SAMPLE_FILE = _ROOT / "sample_data" / "sample_reviews.json"
_MISSING = "NoSuchKey"


def _read(key: str) -> tuple[bool, str | None]:
    """Return (ok, text). text is None if nothing is stored under the key."""
    if config.USE_MOCK_AWS:
        path = _LOCAL_DIR / key
        return True, path.read_text(encoding="utf-8") if path.exists() else None

    response = call_aws("s3", "get_object", quiet_errors={_MISSING}, Bucket=config.S3_BUCKET, Key=key)
    if response is None:
        # call_aws has just logged the failure: a missing key is not an error.
        missing = st.session_state["aws_calls"][-1]["error_code"] == _MISSING
        return missing, None
    return True, response["Body"].read().decode("utf-8")


def _write(key: str, text: str, content_type: str) -> bool:
    if config.USE_MOCK_AWS:
        path = _LOCAL_DIR / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return True
    return (
        call_aws(
            "s3", "put_object", Bucket=config.S3_BUCKET, Key=key, Body=text.encode("utf-8"), ContentType=content_type
        )
        is not None
    )


def _to_json(payload: object) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2)


def load_reviews_or_none(restaurant_id: str) -> list[dict] | None:
    """Like load_reviews, but None if reading failed. Use it before overwriting."""
    key = f"reviews/{restaurant_id}.json"
    ok, text = _read(key)
    if not ok:
        return None
    if text is None:
        if not config.USE_MOCK_AWS:
            return []
        samples = json.loads(_SAMPLE_FILE.read_text(encoding="utf-8"))
        seeded = [r for r in samples if r["restaurant_id"] == restaurant_id]
        save_reviews(restaurant_id, seeded)
        ok, text = _read(key)
        if text is None:
            return []
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        st.error(f"Stored file {key} is not valid JSON.")
        return None


def load_reviews(restaurant_id: str) -> list[dict]:
    """Return the stored reviews, or [] if there are none."""
    return load_reviews_or_none(restaurant_id) or []


def save_reviews(restaurant_id: str, reviews: list[dict]) -> bool:
    """Save the full list, deduplicated by review_id and sorted newest first.

    An empty list is refused, so that a failed load can never wipe stored data.
    """
    if not reviews:
        return False
    unique = {review["review_id"]: review for review in reviews}
    ordered = sorted(unique.values(), key=lambda r: r["timestamp"], reverse=True)
    return _write(f"reviews/{restaurant_id}.json", _to_json(ordered), "application/json")


def save_raw_snapshot(restaurant_id: str, payload: object) -> bool:
    """Save an untouched Outscraper response for data provenance."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return _write(f"raw/{restaurant_id}/{stamp}.json", _to_json(payload), "application/json")


def save_report(restaurant_id: str, markdown: str) -> bool:
    """Save the latest owner report."""
    return _write(f"reports/{restaurant_id}.md", markdown, "text/markdown")


def load_report(restaurant_id: str) -> str | None:
    """Return the latest owner report, or None if there is none."""
    return _read(f"reports/{restaurant_id}.md")[1]
