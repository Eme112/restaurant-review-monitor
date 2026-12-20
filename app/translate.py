"""Amazon Translate: detect each review's language and translate it to English. Owned by Shehryar."""

from functools import lru_cache

from langdetect import DetectorFactory, detect
from langdetect.lang_detect_exception import LangDetectException

from app.aws_tracker import call_aws

DetectorFactory.seed = 0  # langdetect is random by default; a fixed seed gives stable results

MAX_CHARS = 1500  # characters sent to Translate per review, to keep every call cheap
UNKNOWN = "unknown"

# langdetect spells a few codes differently from Amazon Translate.
_CODE_FIXES = {"zh-cn": "zh", "zh-tw": "zh-TW"}

# Source languages Amazon Translate accepts (https://docs.aws.amazon.com/translate/latest/dg/what-is-languages.html).
# A detected code outside this set (e.g. "ne") is sent as "auto", so Translate detects it itself
# instead of rejecting the request on every run.
TRANSLATE_SOURCE_CODES = {
    "af", "am", "ar", "az", "bg", "bn", "bs", "ca", "cs", "cy", "da", "de", "el", "en", "es", "es-MX", "et",
    "fa", "fa-AF", "fi", "fr", "fr-CA", "ga", "gu", "ha", "he", "hi", "hr", "ht", "hu", "hy", "id", "is", "it",
    "ja", "ka", "kk", "kn", "ko", "lt", "lv", "mk", "ml", "mn", "mr", "ms", "mt", "nl", "no", "pa", "pl", "ps",
    "pt", "pt-PT", "ro", "ru", "si", "sk", "sl", "so", "sq", "sr", "sv", "sw", "ta", "te", "th", "tl", "tr",
    "uk", "ur", "uz", "vi", "zh", "zh-TW",
}  # fmt: skip


@lru_cache(maxsize=4096)
def detect_language(text: str) -> str:
    """Return the language code of a text, spelled the way Translate expects, or "unknown"."""
    try:
        code = detect(text)
    except LangDetectException:
        return UNKNOWN
    return _CODE_FIXES.get(code, code)


def pending_reviews(reviews: list[dict], max_items: int | None = None) -> list[dict]:
    """Reviews without text_en, in storage order (the next ones translate_reviews will process)."""
    pending = [review for review in reviews if review.get("text_en") is None]
    return pending if max_items is None else pending[:max_items]


def characters_to_translate(reviews: list[dict]) -> tuple[int, int]:
    """Return (reviews that need Translate, characters they would send). English reviews are free."""
    needed = [r for r in reviews if detect_language(r["text_original"]) != "en"]
    return len(needed), sum(min(len(r["text_original"]), MAX_CHARS) for r in needed)


def _translate(text: str, language: str) -> dict | None:
    """One TranslateText call. Uses "auto" when our own detection failed or Translate can't take the code."""
    source = language if language in TRANSLATE_SOURCE_CODES else "auto"
    return call_aws("translate", "translate_text", Text=text, SourceLanguageCode=source, TargetLanguageCode="en")


def translate_reviews(reviews: list[dict], max_items: int = 20) -> tuple[list[dict], dict]:
    """Fill language and text_en for up to max_items reviews that have no text_en yet.

    English reviews are copied into text_en without an AWS call. The others are sent to
    Amazon Translate, cut to MAX_CHARS characters. When a call fails, text_en stays None,
    so the review is retried on the next run. Reviews are updated in place.
    Returns (reviews, stats) with stats keys processed, translated, already_english,
    failed and characters_sent (characters sent to Translate, failed calls included).
    """
    pending = pending_reviews(reviews, max_items)
    stats = {"processed": len(pending), "translated": 0, "already_english": 0, "failed": 0, "characters_sent": 0}

    for review in pending:
        language = detect_language(review["text_original"])
        review["language"] = language
        if language == "en":
            review["text_en"] = review["text_original"]
            stats["already_english"] += 1
            continue

        text = review["text_original"][:MAX_CHARS]
        stats["characters_sent"] += len(text)
        response = _translate(text, language)
        if response is None or not response.get("TranslatedText"):
            stats["failed"] += 1
            continue

        review["text_en"] = response["TranslatedText"]
        detected = response.get("SourceLanguageCode")
        if detected and detected != "auto":
            review["language"] = detected  # Translate's own detection wins when it differs
        stats["translated"] += 1

    return reviews, stats
