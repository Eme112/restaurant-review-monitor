"""Login gate. The app must not work without it."""

import hmac
import os

import streamlit as st


def _matches(given: str, expected: str) -> bool:
    return hmac.compare_digest(given.encode("utf-8"), expected.encode("utf-8"))


def _log_out() -> None:
    st.session_state["authenticated"] = False


def require_login() -> None:
    """Stop the script unless the user is logged in."""
    username = os.environ.get("APP_USERNAME")
    password = os.environ.get("APP_PASSWORD")
    if not username or not password:
        st.error("Login is not configured.")
        st.stop()

    if st.session_state.get("authenticated"):
        st.sidebar.button("Log out", on_click=_log_out)
        return

    with st.form("login"):
        given_user = st.text_input("Username")
        given_password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in")
    if submitted:
        user_ok = _matches(given_user, username)
        password_ok = _matches(given_password, password)
        if user_ok and password_ok:
            st.session_state["authenticated"] = True
            st.rerun()
        st.error("Wrong username or password")
    st.stop()
