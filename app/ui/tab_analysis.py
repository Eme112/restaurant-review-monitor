"""Analysis tab: Comprehend, Bedrock topics, owner report and comparison. Owned by Sebastian."""

import json
from collections import Counter

import pandas as pd
import streamlit as st

from app import analysis, bedrock, config, schema, storage

_COMPARISON_KEY = "analysis_comparison"


def _show_progress(reviews: list[dict]) -> None:
    """Counters for each enrichment step."""
    with_text = sum(r.get("text_en") is not None for r in reviews)
    columns = st.columns(5)
    columns[0].metric("Reviews", len(reviews))
    columns[1].metric("With English text", with_text)
    columns[2].metric("With sentiment", sum(r.get("sentiment") is not None for r in reviews))
    columns[3].metric("With key phrases", sum(r.get("key_phrases") is not None for r in reviews))
    columns[4].metric("With topics", sum(r.get("topics") is not None for r in reviews))
    missing = len(reviews) - with_text
    if missing:
        st.info(f"{missing} reviews have no English text yet. Run the Translate tab first.")


def _save(restaurant_id: str, reviews: list[dict]) -> None:
    if not storage.save_reviews(restaurant_id, reviews):
        st.error("Could not save the reviews.")


def _comprehend_step(restaurant_id: str, reviews: list[dict]) -> None:
    st.subheader("Step A — Sentiment and key phrases (Comprehend)")
    limit = st.slider("Reviews to analyze", min_value=5, max_value=100, value=25, key="comprehend_limit")
    if not st.button("Run Comprehend (sentiment + key phrases)", key="comprehend_button"):
        return
    with st.spinner("Calling Comprehend…"):
        _, stats = analysis.analyze_reviews(reviews, max_items=limit)
    if stats["processed"] == 0:
        st.info("Nothing to do: every review with English text already has sentiment and key phrases.")
        return
    if stats["sentiment_done"] or stats["key_phrases_done"]:
        _save(restaurant_id, reviews)
    message = (
        f"Processed {stats['processed']} reviews in {stats['calls']} calls: "
        f"{stats['sentiment_done']} sentiments, {stats['key_phrases_done']} key phrase sets."
    )
    if stats["failed"]:
        st.warning(f"{message} {stats['failed']} failed and will be retried next run.")
    else:
        st.success(message)


def _topics_step(restaurant_id: str, reviews: list[dict]) -> None:
    st.subheader("Step B — Topics (Bedrock Nova Lite)")
    limit = st.slider("Reviews to classify", min_value=10, max_value=100, value=20, key="topics_limit")
    if not st.button("Classify topics with Bedrock", key="topics_button"):
        return
    with st.spinner("Calling Bedrock…"):
        _, stats = bedrock.classify_topics(reviews, max_items=limit)
    if stats["processed"] == 0:
        st.info("Nothing to do: every review with English text already has topics.")
        return
    if stats["classified"]:
        _save(restaurant_id, reviews)
    message = f"Classified {stats['classified']} of {stats['processed']} reviews in {stats['calls']} calls."
    if stats["failed"]:
        st.warning(f"{message} {stats['failed']} failed and will be retried next run.")
    else:
        st.success(message)


def _show_results(reviews: list[dict]) -> None:
    """Quick in-app view: sentiment distribution, topic table, negative key phrases."""
    st.subheader("Results")
    analyzed = [r for r in reviews if r.get("sentiment")]
    classified = [r for r in reviews if r.get("topics") is not None]
    if not analyzed and not classified:
        st.caption("No results yet: run step A and step B.")
        return

    left, right = st.columns(2)
    with left:
        st.markdown(f"**Sentiment** ({len(analyzed)} reviews)")
        counts = Counter(r["sentiment"] for r in analyzed)
        st.bar_chart(pd.Series({s: counts[s] for s in schema.SENTIMENTS}, name="reviews"))
    with right:
        st.markdown(f"**Topics × sentiment** ({len(classified)} reviews)")
        table = pd.DataFrame(0, index=schema.TOPICS, columns=schema.TOPIC_SENTIMENTS)
        for review in classified:
            for item in review["topics"]:
                table.loc[item["topic"], item["sentiment"]] += 1
        st.dataframe(table)

    phrases = Counter(p for r in analyzed if r["sentiment"] == "NEGATIVE" for p in r.get("key_phrases") or [])
    st.markdown("**Top key phrases in negative reviews**")
    if phrases:
        top = pd.DataFrame(phrases.most_common(10), columns=["key phrase", "negative reviews"])
        st.dataframe(top, hide_index=True)
    else:
        st.caption("No negative reviews with key phrases yet.")


def _report_step(restaurant_id: str, reviews: list[dict]) -> None:
    st.subheader("Step C — Owner report (Bedrock)")
    report = None
    if st.button("Generate owner report", key="report_button"):
        with st.spinner("Writing the report…"):
            report = bedrock.generate_owner_report(restaurant_id, reviews)
        if report is not None:
            st.success("Report generated and saved.")
    if report is None:
        report = storage.load_report(restaurant_id)
    if report:
        with st.container(border=True):
            st.markdown(report)
    else:
        st.caption("No report saved yet.")


def _comparison_step() -> None:
    st.subheader("Step D — Compare both restaurants (Bedrock)")
    if st.button("Compare both restaurants", key="compare_button"):
        facts = [bedrock.compute_facts(storage.load_reviews(rid)) for rid in config.RESTAURANTS]
        if any(f["n_with_sentiment"] == 0 for f in facts):
            st.warning("Run steps A and B for both restaurants first.")
        else:
            with st.spinner("Comparing…"):
                result = bedrock.compare_restaurants(*facts)
            if result is not None:
                st.session_state[_COMPARISON_KEY] = result
    if _COMPARISON_KEY in st.session_state:
        with st.container(border=True):
            st.markdown(st.session_state[_COMPARISON_KEY])


def render(restaurant_id: str) -> None:
    """Run the analysis steps for one restaurant and show the results."""
    reviews = storage.load_reviews_or_none(restaurant_id)
    if reviews is None:
        st.error("Could not load the reviews, so nothing can be analyzed right now.")
        return
    if not reviews:
        st.info("No reviews stored yet. Fetch some in the Reviews tab.")
        return

    progress = st.container()
    _comprehend_step(restaurant_id, reviews)
    _topics_step(restaurant_id, reviews)
    with progress:
        _show_progress(reviews)
    _show_results(reviews)
    _report_step(restaurant_id, reviews)
    _comparison_step()

    st.download_button(
        "Download enriched reviews (JSON)",
        data=json.dumps(reviews, ensure_ascii=False, indent=2),
        file_name=f"{restaurant_id}_reviews.json",
        mime="application/json",
        key="download_reviews",
    )
