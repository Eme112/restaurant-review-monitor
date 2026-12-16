"""Reviews tab: fetch and browse the stored reviews."""

import pandas as pd
import streamlit as st

from app import config, ingest, storage


def _fetch_section(restaurant_id: str) -> None:
    st.subheader("Fetch new reviews")
    limit = st.number_input(
        "Number of reviews", min_value=5, max_value=config.MAX_FETCH_PER_CLICK, value=20, key="fetch_limit"
    )
    only_new = st.checkbox("Only reviews newer than the latest stored one", value=True, key="fetch_only_new")
    if not st.button("Fetch reviews", key="fetch_button"):
        return
    with st.spinner("Fetching reviews…"):
        outcome = ingest.fetch_reviews(restaurant_id, int(limit), only_new)
    if outcome["error"]:
        st.error(outcome["error"])
    else:
        st.success(f"Fetched {outcome['fetched']} reviews, {outcome['new']} new.")


def _show_metrics(reviews: list[dict]) -> None:
    data = pd.DataFrame(reviews)
    columns = st.columns(4)
    columns[0].metric("Reviews", len(data))
    columns[1].metric("Average rating", f"{data['rating'].mean():.2f}")
    columns[2].metric("Newest review", data["date"].max())
    columns[3].metric("Sample data", f"{(data['source'] == 'sample').mean():.0%}")


def render(restaurant_id: str) -> None:
    """Show metrics, the fetch form, the review table and the rating distribution."""
    metrics = st.container()
    _fetch_section(restaurant_id)

    reviews = storage.load_reviews(restaurant_id)
    if not reviews:
        st.info("No reviews stored yet.")
        return
    with metrics:
        _show_metrics(reviews)

    data = pd.DataFrame(reviews).sort_values("timestamp", ascending=False)
    st.subheader("Reviews")
    st.dataframe(data[["date", "rating", "language", "text_original"]], hide_index=True)
    st.subheader("Rating distribution")
    st.bar_chart(data["rating"].value_counts().reindex(range(1, 6), fill_value=0))
