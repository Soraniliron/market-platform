from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from scanner.session_vwap import (
    calculate_active_session_vwap,
    calculate_premarket_vwap,
    calculate_session_vwap,
)


NEW_YORK = ZoneInfo(
    "America/New_York"
)


def timestamp_ms(
    hour: int,
    minute: int,
) -> int:
    value = datetime(
        2026,
        8,
        7,
        hour,
        minute,
        tzinfo=NEW_YORK,
    )

    return int(
        value.timestamp()
        * 1000
    )


def test_calculates_weighted_session_vwap() -> None:
    bars = [
        {
            "t": timestamp_ms(
                9,
                30,
            ),
            "vw": 100.0,
            "v": 100.0,
        },
        {
            "t": timestamp_ms(
                9,
                31,
            ),
            "vw": 102.0,
            "v": 300.0,
        },
    ]

    result = calculate_session_vwap(
        bars
    )

    assert result == pytest.approx(
        101.5
    )


def test_excludes_premarket_bars_from_regular_session() -> None:
    bars = [
        {
            "t": timestamp_ms(
                8,
                0,
            ),
            "vw": 50.0,
            "v": 10_000.0,
        },
        {
            "t": timestamp_ms(
                9,
                30,
            ),
            "vw": 100.0,
            "v": 100.0,
        },
        {
            "t": timestamp_ms(
                9,
                31,
            ),
            "vw": 102.0,
            "v": 100.0,
        },
    ]

    result = calculate_session_vwap(
        bars
    )

    assert result == pytest.approx(
        101.0
    )


def test_excludes_after_hours_bars() -> None:
    bars = [
        {
            "t": timestamp_ms(
                15,
                59,
            ),
            "vw": 100.0,
            "v": 100.0,
        },
        {
            "t": timestamp_ms(
                16,
                0,
            ),
            "vw": 200.0,
            "v": 1000.0,
        },
    ]

    result = calculate_session_vwap(
        bars
    )

    assert result == pytest.approx(
        100.0
    )


def test_rejects_when_no_regular_session_data() -> None:
    bars = [
        {
            "t": timestamp_ms(
                8,
                0,
            ),
            "vw": 100.0,
            "v": 100.0,
        },
        {
            "t": timestamp_ms(
                17,
                0,
            ),
            "vw": 101.0,
            "v": 100.0,
        },
    ]

    with pytest.raises(
        ValueError,
        match=(
            "No valid regular-session bars"
        ),
    ):
        calculate_session_vwap(
            bars
        )


def test_calculates_weighted_premarket_vwap() -> None:
    bars = [
        {
            "t": timestamp_ms(
                8,
                0,
            ),
            "vw": 100.0,
            "v": 100.0,
        },
        {
            "t": timestamp_ms(
                8,
                1,
            ),
            "vw": 102.0,
            "v": 300.0,
        },
    ]

    result = calculate_premarket_vwap(
        bars
    )

    assert result == pytest.approx(
        101.5
    )


def test_premarket_vwap_excludes_regular_session() -> None:
    bars = [
        {
            "t": timestamp_ms(
                8,
                0,
            ),
            "vw": 100.0,
            "v": 100.0,
        },
        {
            "t": timestamp_ms(
                9,
                30,
            ),
            "vw": 200.0,
            "v": 10_000.0,
        },
    ]

    result = calculate_premarket_vwap(
        bars
    )

    assert result == pytest.approx(
        100.0
    )


def test_active_session_uses_premarket_before_open() -> None:
    bars = [
        {
            "t": timestamp_ms(
                8,
                0,
            ),
            "vw": 100.0,
            "v": 100.0,
        },
        {
            "t": timestamp_ms(
                8,
                1,
            ),
            "vw": 102.0,
            "v": 300.0,
        },
    ]

    result = calculate_active_session_vwap(
        bars
    )

    assert result == pytest.approx(
        101.5
    )


def test_active_session_switches_to_regular_after_open() -> None:
    bars = [
        {
            "t": timestamp_ms(
                8,
                0,
            ),
            "vw": 50.0,
            "v": 10_000.0,
        },
        {
            "t": timestamp_ms(
                9,
                30,
            ),
            "vw": 100.0,
            "v": 100.0,
        },
        {
            "t": timestamp_ms(
                9,
                31,
            ),
            "vw": 102.0,
            "v": 300.0,
        },
    ]

    result = calculate_active_session_vwap(
        bars
    )

    assert result == pytest.approx(
        101.5
    )
    