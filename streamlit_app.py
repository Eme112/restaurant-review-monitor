"""Entry point: login, sidebar, tabs and the "Under the hood" panel."""

import os

import streamlit as st

from app import auth, config, under_the_hood
from app.ui import tab_analysis, tab_reviews, tab_translate

st.set_page_config(page_title="Restaurant Review Monitor", layout="wide")
st.title("Restaurant Review Monitor")
auth.require_login()

if not config.USE_MOCK_AWS:
    required = ["AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_DEFAULT_REGION", "S3_BUCKET"]
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        st.error(f"Missing environment variables: {', '.join(missing)}")
        st.stop()

with st.sidebar:
    restaurant_id = st.selectbox(
        "Restaurant",
        options=list(config.RESTAURANTS),
        format_func=lambda key: config.RESTAURANTS[key]["name"],
        key="restaurant_id",
    )
    if config.USE_MOCK_AWS:
        st.warning("MOCK MODE — no AWS calls")

reviews_tab, translate_tab, analysis_tab = st.tabs(["Reviews", "Translate", "Analysis"])
with reviews_tab:
    tab_reviews.render(restaurant_id)
with translate_tab:
    tab_translate.render(restaurant_id)
with analysis_tab:
    tab_analysis.render(restaurant_id)

under_the_hood.render_panel()
