"""Dev helper: copy text_original into text_en for the local mock reviews.

Temporary stand-in for the Translate step until Shehryar's part is merged.
Works only in mock mode (USE_MOCK_AWS=1) on .local_data/, never on S3.

Run: uv run --env-file .env python scripts/sebastian_fake_translate.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config, storage  # noqa: E402


def main() -> None:
    """Fill text_en where it is still null, for every restaurant."""
    if not config.USE_MOCK_AWS:
        sys.exit("Refusing to run: set USE_MOCK_AWS=1 (this helper must never touch S3).")
    for restaurant_id in config.RESTAURANTS:
        reviews = storage.load_reviews(restaurant_id)
        filled = 0
        for review in reviews:
            if review.get("text_en") is None and review.get("text_original"):
                review["text_en"] = review["text_original"]
                filled += 1
        if filled:
            storage.save_reviews(restaurant_id, reviews)
        print(f"{restaurant_id}: filled text_en for {filled} of {len(reviews)} reviews")


if __name__ == "__main__":
    main()
