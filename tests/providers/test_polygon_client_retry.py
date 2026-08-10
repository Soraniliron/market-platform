from __future__ import annotations

from unittest.mock import Mock

import pytest
import requests

from importer.polygon_client import PolygonClient


def build_client() -> PolygonClient:
    client = object.__new__(
        PolygonClient
    )

    client.api_key = "test-key"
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
        "results": [],
    }

    return response


def test_get_retries_after_connection_error(
    monkeypatch,
) -> None:
    client = build_client()

    response = build_ok_response()

    client.session.get.side_effect = [
        requests.ConnectionError(
            "temporary connection failure"
        ),
        response,
    ]

    monkeypatch.setattr(
        "importer.polygon_client.time.sleep",
        Mock(),
    )

    result = client._get(
        "/v2/test"
    )

    assert result["status"] == "OK"

    assert (
        client.session.get.call_count
        == 2
    )


def test_get_retries_after_timeout(
    monkeypatch,
) -> None:
    client = build_client()

    response = build_ok_response()

    client.session.get.side_effect = [
        requests.ReadTimeout(
            "temporary timeout"
        ),
        response,
    ]

    monkeypatch.setattr(
        "importer.polygon_client.time.sleep",
        Mock(),
    )

    result = client._get(
        "/v2/test"
    )

    assert result["status"] == "OK"

    assert (
        client.session.get.call_count
        == 2
    )


def test_get_stops_after_retry_limit(
    monkeypatch,
) -> None:
    client = build_client()

    client.session.get.side_effect = (
        requests.ConnectionError(
            "provider unavailable"
        )
    )

    monkeypatch.setattr(
        "importer.polygon_client.time.sleep",
        Mock(),
    )

    with pytest.raises(
        requests.ConnectionError,
        match="provider unavailable",
    ):
        client._get(
            "/v2/test"
        )

    assert (
        client.session.get.call_count
        == 3
    )


def test_get_does_not_retry_client_error(
    monkeypatch,
) -> None:
    client = build_client()

    response = Mock()

    http_error = (
        requests.HTTPError(
            "400 client error"
        )
    )

    response.raise_for_status.side_effect = (
        http_error
    )

    client.session.get.return_value = (
        response
    )

    sleep_mock = Mock()

    monkeypatch.setattr(
        "importer.polygon_client.time.sleep",
        sleep_mock,
    )

    with pytest.raises(
        requests.HTTPError,
    ):
        client._get(
            "/v2/test"
        )

    assert (
        client.session.get.call_count
        == 1
    )

    sleep_mock.assert_not_called()


def test_retry_uses_backoff(
    monkeypatch,
) -> None:
    client = build_client()

    response = build_ok_response()

    client.session.get.side_effect = [
        requests.ConnectionError(
            "temporary failure"
        ),
        response,
    ]

    sleep_mock = Mock()

    monkeypatch.setattr(
        "importer.polygon_client.time.sleep",
        sleep_mock,
    )

    client._get(
        "/v2/test"
    )

    sleep_mock.assert_called_once()

    delay = (
        sleep_mock.call_args.args[0]
    )

    assert delay > 0
    