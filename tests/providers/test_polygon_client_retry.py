from __future__ import annotations

from unittest.mock import Mock, patch

import pytest
import requests

import importer.polygon_client as polygon_client_module
from importer.polygon_client import PolygonClient


def build_client() -> PolygonClient:
    client = PolygonClient.__new__(
        PolygonClient
    )

    client.api_key = "test-api-key"
    client.base_url = (
        "https://example.test"
    )
    client.session = Mock()

    return client


def build_ok_response() -> Mock:
    response = Mock()

    response.raise_for_status.return_value = (
        None
    )

    response.json.return_value = {
        "status": "OK",
        "results": [
            {
                "t": 1,
                "o": 100.0,
                "h": 101.0,
                "l": 99.0,
                "c": 100.5,
                "v": 1_000.0,
            }
        ],
    }

    return response


def test_get_retries_after_connection_error() -> None:
    client = build_client()

    response = build_ok_response()

    client.session.get.side_effect = [
        requests.ConnectionError(
            "temporary connection failure"
        ),
        response,
    ]

    with patch.object(
        polygon_client_module.time,
        "sleep",
        new=Mock(),
    ):
        result = client._get(
            "/v2/aggs/ticker/AAPL/"
            "range/1/minute/"
            "2026-08-10/2026-08-10"
        )

    assert result["status"] == "OK"

    assert (
        client.session.get.call_count
        == 2
    )


def test_get_retries_after_timeout() -> None:
    client = build_client()

    response = build_ok_response()

    client.session.get.side_effect = [
        requests.ReadTimeout(
            "temporary timeout"
        ),
        response,
    ]

    with patch.object(
        polygon_client_module.time,
        "sleep",
        new=Mock(),
    ):
        result = client._get(
            "/v2/aggs/ticker/AAPL/"
            "range/1/minute/"
            "2026-08-10/2026-08-10"
        )

    assert result["status"] == "OK"

    assert (
        client.session.get.call_count
        == 2
    )


def test_get_stops_after_retry_limit() -> None:
    client = build_client()

    client.session.get.side_effect = (
        requests.ConnectionError(
            "provider unavailable"
        )
    )

    with patch.object(
        polygon_client_module.time,
        "sleep",
        new=Mock(),
    ):
        with pytest.raises(
            requests.ConnectionError,
            match="provider unavailable",
        ):
            client._get(
                "/v2/aggs/ticker/AAPL/"
                "range/1/minute/"
                "2026-08-10/2026-08-10"
            )

    assert (
        client.session.get.call_count
        == polygon_client_module
        .REQUEST_MAX_ATTEMPTS
    )


def test_get_does_not_retry_client_error() -> None:
    client = build_client()

    response = Mock()

    http_error = requests.HTTPError(
        "400 client error"
    )

    response.raise_for_status.side_effect = (
        http_error
    )

    client.session.get.return_value = (
        response
    )

    sleep_mock = Mock()

    with patch.object(
        polygon_client_module.time,
        "sleep",
        new=sleep_mock,
    ):
        with pytest.raises(
            requests.HTTPError,
            match="400 client error",
        ):
            client._get(
                "/v2/aggs/ticker/AAPL/"
                "range/1/minute/"
                "2026-08-10/2026-08-10"
            )

    assert (
        client.session.get.call_count
        == 1
    )

    sleep_mock.assert_not_called()


def test_retry_uses_backoff() -> None:
    client = build_client()

    response = build_ok_response()

    client.session.get.side_effect = [
        requests.ConnectionError(
            "temporary failure"
        ),
        response,
    ]

    sleep_mock = Mock()

    with patch.object(
        polygon_client_module.time,
        "sleep",
        new=sleep_mock,
    ):
        result = client._get(
            "/v2/aggs/ticker/AAPL/"
            "range/1/minute/"
            "2026-08-10/2026-08-10"
        )

    assert result["status"] == "OK"

    assert (
        client.session.get.call_count
        == 2
    )

    assert (
        sleep_mock.call_count
        == 1
    )

    delay = (
        sleep_mock.call_args.args[0]
    )

    assert delay == (
        polygon_client_module
        .REQUEST_RETRY_BACKOFF_SECONDS
    )


def test_retry_backoff_increases_after_each_failure() -> None:
    client = build_client()

    response = build_ok_response()

    client.session.get.side_effect = [
        requests.ConnectionError(
            "failure one"
        ),
        requests.ReadTimeout(
            "failure two"
        ),
        response,
    ]

    sleep_mock = Mock()

    with patch.object(
        polygon_client_module.time,
        "sleep",
        new=sleep_mock,
    ):
        result = client._get(
            "/v2/aggs/ticker/AAPL/"
            "range/1/minute/"
            "2026-08-10/2026-08-10"
        )

    assert result["status"] == "OK"

    assert (
        client.session.get.call_count
        == 3
    )

    assert (
        sleep_mock.call_count
        == 2
    )

    delays = [
        call.args[0]
        for call in sleep_mock.call_args_list
    ]

    assert delays == [
        polygon_client_module
        .REQUEST_RETRY_BACKOFF_SECONDS,
        polygon_client_module
        .REQUEST_RETRY_BACKOFF_SECONDS
        * 2,
    ]
    