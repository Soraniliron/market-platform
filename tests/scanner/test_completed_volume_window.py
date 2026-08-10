from __future__ import annotations

from datetime import date, datetime
from unittest.mock import Mock
from zoneinfo import ZoneInfo

import pytest

from scanner.live_context_builder import (
    LiveMarketContextBuilder,
)


NEW_YORK = ZoneInfo(
    "America/New_York"
)


def timestamp_ms(
    *,
    day: int,
    hour: int,
    minute: int,
) -> int:
    value = datetime(
        2026,
        8,
        day,
        hour,
        minute,
        tzinfo=NEW_YORK,
    )

    return int(
        value.timestamp()
        * 1000
    )


def build_bar(
    *,
    day: int,
    hour: int,
    minute: int,
    volume: float,
    close: float = 100.0,
) -> dict:
    return {
        "o": close,
        "h": close + 1.0,
        "l": close - 1.0,
        "c": close,
        "v": volume,
        "vw": close,
        "t": timestamp_ms(
            day=day,
            hour=hour,
            minute=minute,
        ),
    }


def test_one_minute_uses_last_completed_window() -> None:
    provider = Mock()

    current_day = date(
        2026,
        8,
        10,
    )

    def get_bars_side_effect(
        ticker,
        timeframe_minutes,
        start_date,
        end_date,
    ):
        if start_date == current_day:
            return [
                build_bar(
                    day=10,
                    hour=5,
                    minute=48,
                    volume=100.0,
                ),
                build_bar(
                    day=10,
                    hour=5,
                    minute=49,
                    volume=300.0,
                ),
            ]

        return [
            build_bar(
                day=start_date.day,
                hour=5,
                minute=48,
                volume=50.0,
            ),
            build_bar(
                day=start_date.day,
                hour=5,
                minute=49,
                volume=150.0,
            ),
        ]

    provider.get_bars.side_effect = (
        get_bars_side_effect
    )

    builder = LiveMarketContextBuilder(
        provider=provider,
        lookback_days=2,
    )

    as_of = datetime(
        2026,
        8,
        10,
        5,
        50,
        37,
        tzinfo=NEW_YORK,
    )

    context = builder._build_volume_context(
        ticker="AAPL",
        timeframe_minutes=1,
        trading_date=current_day,
        as_of=as_of,
    )

    assert context.current_volume == 300.0

    assert (
        context.previous_window_volume
        == 100.0
    )

    assert (
        context.average_volume_same_window
        == 150.0
    )


@pytest.mark.parametrize(
    (
        "timeframe_minutes",
        "as_of_hour",
        "as_of_minute",
        "expected_hour",
        "expected_minute",
    ),
    [
        (
            1,
            5,
            50,
            5,
            49,
        ),
        (
            5,
            5,
            50,
            5,
            45,
        ),
        (
            15,
            5,
            50,
            5,
            30,
        ),
    ],
)
def test_completed_window_alignment(
    timeframe_minutes: int,
    as_of_hour: int,
    as_of_minute: int,
    expected_hour: int,
    expected_minute: int,
) -> None:
    as_of = datetime(
        2026,
        8,
        10,
        as_of_hour,
        as_of_minute,
        37,
        tzinfo=NEW_YORK,
    )

    result = (
        LiveMarketContextBuilder
        ._last_completed_window_start(
            value=as_of,
            timeframe_minutes=(
                timeframe_minutes
            ),
        )
    )

    assert result.hour == expected_hour
    assert result.minute == expected_minute
    assert result.second == 0
    assert result.microsecond == 0


def test_completed_window_at_exact_boundary_uses_previous_window() -> None:
    as_of = datetime(
        2026,
        8,
        10,
        6,
        0,
        0,
        tzinfo=NEW_YORK,
    )

    result = (
        LiveMarketContextBuilder
        ._last_completed_window_start(
            value=as_of,
            timeframe_minutes=5,
        )
    )

    assert result.hour == 5
    assert result.minute == 55


def test_current_unfinished_window_is_not_used() -> None:
    provider = Mock()

    current_day = date(
        2026,
        8,
        10,
    )

    def get_bars_side_effect(
        ticker,
        timeframe_minutes,
        start_date,
        end_date,
    ):
        if start_date == current_day:
            return [
                build_bar(
                    day=10,
                    hour=5,
                    minute=49,
                    volume=300.0,
                ),
                build_bar(
                    day=10,
                    hour=5,
                    minute=50,
                    volume=9999.0,
                ),
            ]

        return [
            build_bar(
                day=start_date.day,
                hour=5,
                minute=49,
                volume=150.0,
            )
        ]

    provider.get_bars.side_effect = (
        get_bars_side_effect
    )

    builder = LiveMarketContextBuilder(
        provider=provider,
        lookback_days=2,
    )

    as_of = datetime(
        2026,
        8,
        10,
        5,
        50,
        37,
        tzinfo=NEW_YORK,
    )

    context = builder._build_volume_context(
        ticker="AAPL",
        timeframe_minutes=1,
        trading_date=current_day,
        as_of=as_of,
    )

    assert context.current_volume == 300.0

    assert (
        context.current_volume
        != 9999.0
    )
    