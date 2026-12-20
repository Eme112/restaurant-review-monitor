"""The "Under the hood" panel: every AWS call of this session, with its estimated cost. Owned by Shehryar."""

from datetime import datetime, timezone

import pandas as pd
import streamlit as st

from app.aws_tracker import clear_call_log, get_call_log

EXTERNAL_SERVICES = {"outscraper"}  # logged with record_external_call: shown, but not counted as AWS calls
# Storage reads a file that does not exist yet (e.g. no owner report saved): logged, but not a failure.
EXPECTED_ERROR_CODES = {"NoSuchKey"}

_LOG_FIELDS = ["timestamp", "service", "operation", "request_id", "latency_ms", "status", "error_code", "cost_usd"]
_COST_FORMAT = st.column_config.NumberColumn(format="%.7f")  # 7 decimals: an S3 GET costs $0.0000004
# The graded columns (service, operation, request ID, latency, cost) come first and are wide enough to read.
_CALL_COLUMNS = {
    "Time (UTC)": st.column_config.TextColumn(width=68),
    "Service": st.column_config.TextColumn(width=112),
    "Operation": st.column_config.TextColumn(width=168),
    "Request ID": st.column_config.TextColumn(width=258),
    "Latency (ms)": st.column_config.NumberColumn(format="%.1f", width=82),
    "Est. cost (USD)": st.column_config.NumberColumn(format="%.7f", width=98),
    "Status": st.column_config.TextColumn(width=62),
    "Error code": st.column_config.TextColumn(width=80),
}


def _with_flags(log: pd.DataFrame) -> pd.DataFrame:
    """Add boolean columns: a real error, and an expected "not found" (see EXPECTED_ERROR_CODES)."""
    error = log["status"] == "error"
    expected = log["error_code"].isin(EXPECTED_ERROR_CODES)
    return log.assign(real_error=error & ~expected, not_found=error & expected)


def _show_metrics(log: pd.DataFrame) -> None:
    """Totals for the AWS calls (external calls such as Outscraper are left out)."""
    aws = log[~log["service"].isin(EXTERNAL_SERVICES)]
    columns = st.columns(4)
    columns[0].metric("AWS calls", len(aws))
    columns[1].metric("Successful", int((aws["status"] == "ok").sum()))
    columns[2].metric("Errors", int(aws["real_error"].sum()))
    columns[3].metric("Estimated cost (USD)", f"${aws['cost_usd'].sum():.6f}")
    notes = []
    mocks = int((aws["status"] == "mock").sum())
    if mocks:
        notes.append(f"{mocks} mock calls never reached AWS and cost nothing.")
    not_found = int(aws["not_found"].sum())
    if not_found:
        notes.append(f"{not_found} S3 reads found no file yet (NoSuchKey), e.g. no owner report saved: expected.")
    if notes:
        st.caption(" ".join(notes))


def _show_calls(log: pd.DataFrame) -> None:
    """One row per call, newest first. The CSV download keeps the full timestamp."""
    newest_first = log.iloc[::-1]
    table = pd.DataFrame(
        {
            "Time (UTC)": newest_first["timestamp"].str[11:19],  # HH:MM:SS from the ISO timestamp
            "Service": newest_first["service"],
            "Operation": newest_first["operation"],
            "Request ID": newest_first["request_id"].fillna(""),
            "Latency (ms)": newest_first["latency_ms"],
            "Est. cost (USD)": newest_first["cost_usd"],
            "Status": newest_first["status"],
            "Error code": newest_first["error_code"].fillna(""),
        }
    )
    st.dataframe(table, hide_index=True, width="stretch", column_config=_CALL_COLUMNS)


def _show_per_service(log: pd.DataFrame) -> None:
    """Calls, successful calls, errors and cost per service."""
    summary = log.groupby("service").agg(
        calls=("status", "size"),
        successful=("status", lambda status: int(status.isin(["ok", "external"]).sum())),
        errors=("real_error", "sum"),
        not_found=("not_found", "sum"),
        mock=("status", lambda status: int((status == "mock").sum())),
        cost_usd=("cost_usd", "sum"),
    )
    summary = summary.reset_index().rename(
        columns={
            "service": "Service",
            "calls": "Calls",
            "successful": "Successful",
            "errors": "Errors",
            "not_found": "Not found",
            "mock": "Mock",
            "cost_usd": "Est. cost (USD)",
        }
    )
    st.markdown("**Per service**")
    st.dataframe(summary, hide_index=True, column_config={"Est. cost (USD)": _COST_FORMAT})


def render_panel() -> None:
    """Show every AWS call of this session: service, operation, request ID, latency, status and cost."""
    with st.expander("Under the hood — every AWS call", expanded=False):
        records = get_call_log()
        if not records:
            st.caption("No AWS calls yet in this session.")
            return

        log = _with_flags(pd.DataFrame(records, columns=_LOG_FIELDS))
        _show_metrics(log)
        _show_calls(log)
        _show_per_service(log)

        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        left, right = st.columns(2)
        left.download_button(
            "Download call log (CSV)",
            data=log.to_csv(index=False),
            file_name=f"aws_call_log_{stamp}.csv",
            mime="text/csv",
            key="call_log_download",
        )
        right.button("Clear log", on_click=clear_call_log, key="call_log_clear")
