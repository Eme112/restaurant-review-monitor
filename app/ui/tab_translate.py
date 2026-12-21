"""Translate tab: detect each review's language and translate it to English. Owned by Shehryar."""

import pandas as pd
import streamlit as st

from app import pricing, storage, translate


def _show_counts(reviews: list[dict]) -> None:
    """Counters and the language mix of the reviews processed so far."""
    pending = translate.pending_reviews(reviews)
    pending_foreign, _ = translate.characters_to_translate(pending)
    columns = st.columns(4)
    columns[0].metric("Reviews", len(reviews))
    columns[1].metric("With English text", len(reviews) - len(pending))
    columns[2].metric("Pending", len(pending))
    columns[3].metric("To translate", pending_foreign, help="Pending reviews not in English (langdetect, free).")

    languages = pd.Series([r["language"] for r in reviews if r.get("language")], name="reviews")
    st.markdown(f"**Languages** ({len(languages)} reviews)")
    if languages.empty:
        st.caption("No languages detected yet: translate some reviews first.")
    else:
        st.bar_chart(languages.value_counts(), x_label="language", y_label="reviews", height=250)


def _translate_step(restaurant_id: str, reviews: list[dict]) -> None:
    """Cost estimate, then the button that translates the next batch of pending reviews."""
    st.subheader("Translate to English (Amazon Translate)")
    limit = st.slider("Reviews to process this run", min_value=1, max_value=100, value=20, key="translate_limit")
    estimate = st.empty()  # filled below, so it always describes the next batch
    if st.button("Translate pending reviews", key="translate_button"):
        _run(restaurant_id, reviews, limit)

    batch = translate.pending_reviews(reviews, limit)
    to_translate, characters = translate.characters_to_translate(batch)
    estimate.caption(
        f"Next run: {len(batch)} pending reviews. {len(batch) - to_translate} are already in English (free) and "
        f"{to_translate} go to Amazon Translate: {characters:,} characters, "
        f"estimated cost ${pricing.estimate_translate_cost(characters):.6f}."
    )


def _run(restaurant_id: str, reviews: list[dict], limit: int) -> None:
    if not translate.pending_reviews(reviews, limit):
        st.info("Nothing to do: every review already has English text.")
        return
    with st.spinner("Translating…"):
        _, stats = translate.translate_reviews(reviews, max_items=limit)
    if (stats["translated"] or stats["already_english"]) and not storage.save_reviews(restaurant_id, reviews):
        st.error("Could not save the reviews.")
        return
    message = (
        f"Processed {stats['processed']} reviews: {stats['translated']} translated, "
        f"{stats['already_english']} already in English, {stats['characters_sent']:,} characters sent to Translate."
    )
    if stats["failed"]:
        st.warning(f"{message} {stats['failed']} failed and will be retried next run.")
    else:
        st.success(message)


def _show_translations(reviews: list[dict]) -> None:
    st.subheader("Translated reviews")
    done = [r for r in reviews if r.get("text_en") is not None]
    if not done:
        st.caption("No translated reviews yet.")
        return
    table = pd.DataFrame(done)[["date", "rating", "language", "text_original", "text_en"]]
    st.dataframe(
        table,
        hide_index=True,
        width="stretch",
        column_config={
            "text_original": st.column_config.TextColumn("Original text", width="large"),
            "text_en": st.column_config.TextColumn("English text", width="large"),
        },
    )


def render(restaurant_id: str) -> None:
    """Show the translation progress, the cost estimate, the Translate button and the results."""
    reviews = storage.load_reviews_or_none(restaurant_id)
    if reviews is None:
        st.error("Could not load the reviews, so nothing can be translated right now.")
        return
    if not reviews:
        st.info("No reviews stored yet. Fetch some in the Reviews tab.")
        return

    counts = st.container()
    _translate_step(restaurant_id, reviews)
    with counts:
        _show_counts(reviews)
    _show_translations(reviews)
