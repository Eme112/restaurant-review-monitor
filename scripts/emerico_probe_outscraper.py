"""Print 5 raw Outscraper reviews, to check how non-English text comes back.

Run: uv run --env-file .env python scripts/emerico_probe_outscraper.py
Author fields are left out so the output can be shared.
"""

import io
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from outscraper import ApiClient  # noqa: E402

from app import config  # noqa: E402

if isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout.reconfigure(encoding="utf-8")
response = ApiClient(api_key=os.environ["OUTSCRAPER_API_KEY"]).google_maps_reviews(
    config.RESTAURANTS["figlmueller"]["maps_query"],
    reviews_limit=5,
    sort="newest",
    language="en",
)
reviews = [
    {key: value for key, value in item.items() if not key.startswith(("autor", "author"))}
    for place in response
    for item in place.get("reviews_data") or []
]
print(json.dumps(reviews, ensure_ascii=False, indent=2))
