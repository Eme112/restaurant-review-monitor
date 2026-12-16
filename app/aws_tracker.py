"""The single entry point for AWS calls, plus the log shown under the hood."""

import time
from datetime import datetime, timezone
from functools import lru_cache

import boto3
import streamlit as st
from botocore.client import BaseClient
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app import config, pricing
from app.mocks import MOCKS

_LOG_KEY = "aws_calls"


@lru_cache(maxsize=None)
def _client(service: str) -> BaseClient:
    """One boto3 client per service. Credentials come from the environment."""
    return boto3.client(service, region_name=config.AWS_REGION, config=Config(retries={"max_attempts": 2}))


def _log(
    service: str,
    operation: str,
    *,
    status: str,
    latency_ms: float = 0.0,
    request_id: str | None = None,
    error_code: str | None = None,
    cost_usd: float = 0.0,
) -> None:
    st.session_state.setdefault(_LOG_KEY, []).append(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "service": service,
            "operation": operation,
            "request_id": request_id,
            "latency_ms": round(latency_ms, 1),
            "status": status,
            "error_code": error_code,
            "cost_usd": cost_usd,
        }
    )


def call_aws(service: str, operation: str, *, quiet_errors: set[str] | None = None, **params: object) -> dict | None:
    """Run boto3.client(service).<operation>(**params) and log it.

    service   = boto3 client name: "s3", "translate", "comprehend", "bedrock-runtime"
    operation = boto3 method name, e.g. "translate_text", "converse"
    quiet_errors = error codes that are expected (e.g. {"NoSuchKey"}): they are
    logged and return None, but no error is shown to the user.

    Returns the response dict, or None if the call failed.
    In mock mode returns MOCKS[(service, operation)](params) with no network call.
    """
    if service == "bedrock-runtime" and params.get("modelId") not in config.ALLOWED_BEDROCK_MODELS:
        raise ValueError(f"Bedrock model not allowed: {params.get('modelId')}")

    if config.USE_MOCK_AWS:
        mock = MOCKS.get((service, operation))
        if mock is None:
            raise NotImplementedError(f"No mock for {service}.{operation}")
        response = mock(params)
        _log(service, operation, status="mock", request_id=response.get("ResponseMetadata", {}).get("RequestId"))
        return response

    start = time.perf_counter()
    request_id = None
    try:
        response = getattr(_client(service), operation)(**params)
    except ClientError as error:
        error_code = error.response["Error"]["Code"]
        request_id = error.response.get("ResponseMetadata", {}).get("RequestId")
    except BotoCoreError as error:
        error_code = type(error).__name__
    else:
        latency_ms = (time.perf_counter() - start) * 1000
        try:
            cost_usd = pricing.estimate_cost(service, operation, params, response)
        except Exception:  # a pricing bug must never break a successful call
            cost_usd = 0.0
        _log(
            service,
            operation,
            status="ok",
            latency_ms=latency_ms,
            cost_usd=cost_usd,
            request_id=response.get("ResponseMetadata", {}).get("RequestId"),
        )
        return response

    _log(
        service,
        operation,
        status="error",
        error_code=error_code,
        request_id=request_id,
        latency_ms=(time.perf_counter() - start) * 1000,
    )
    if error_code not in (quiet_errors or set()):
        st.error(f"AWS error in {service}.{operation}: {error_code}")
    return None


def record_external_call(service: str, operation: str, latency_ms: float, ok: bool, note: str = "") -> None:
    """Log a non-AWS call (Outscraper) in the same call log, with cost 0."""
    _log(
        service,
        operation,
        status="external" if ok else "error",
        latency_ms=latency_ms,
        error_code=None if ok else note or None,
    )


def get_call_log() -> list[dict]:
    """Return the calls made in this session, oldest first."""
    return list(st.session_state.get(_LOG_KEY, []))


def clear_call_log() -> None:
    """Empty the call log."""
    st.session_state[_LOG_KEY] = []
