"""The "Under the hood" panel. Owned by Shehryar (this is a stub)."""

import streamlit as st

from app.aws_tracker import get_call_log


def render_panel() -> None:
    """Show the AWS call log. Stub owned by Shehryar."""
    with st.expander("Under the hood — AWS calls"):
        st.dataframe(get_call_log())
