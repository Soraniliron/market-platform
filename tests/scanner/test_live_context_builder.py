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
    year: int = 2026,
    month: int = 8,
    day: int = 7,
    hour: int = 10,
    minute: int = 0,
) -> int:
    value = datetime(
        year,
        month,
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
    close: float,
    vwap: float,
    volume: float,
    year: int = 2026,
    month: int = 8,
    day: int = 7,
    hour: int = 10,
    minute: int = 0,
) -> dict:
    return {
        "o": close,
        "h": close + 1.0,
        "l": close - 1.0,
        "c": close,
        "v": volume,
        "vw": vwap,
        "t": timestamp_ms(
            year=year,
            month=month,
            day=day,
            hour=hour,
            minute=minute,
        ),
    }


def test_builds_live_market_context() -> None:
    provider = Mock()

    current_day = date(
        2026,
        8,
        7,
    )

    def get_bars_side_effect(
        ticker,
        timeframe_minutes,
        start_date,
        end_date,
    ):
        if ticker == "AAPL":
            if start_date == current_day:
                return [
                    build_bar(
                        close=102.0,
                        vwap=101.0,
                        volume=200.0,
                        day=7,
                        hour=10,
                        minute=0,
                    ),
                    build_bar(
                        close=103.0,
                        vwap=102.0,
                        volume=300.0,
                        day=7,
                        hour=10,
                        minute=1,
                    ),
                ]

            day = start_date.day

            return [
                build_bar(
                    close=100.0,
                    vwap=99.5,
                    volume=100.0,
                    day=day,
                    hour=10,
                    minute=0,
                ),
                build_bar(
                    close=101.0,
                    vwap=100.0,
                    volume=150.0,
                    day=day,
                    hour=10,
                    minute=1,
                ),
            ]

        if ticker == "SPY":
            return [
                build_bar(
                    close=510.0,
                    vwap=509.0,
                    volume=1000.0,
                    day=7,
                    hour=10,
                    minute=0,
                )
            ]

        if ticker == "QQQ":
            return [
                build_bar(
                    close=450.0,
                    vwap=451.0,
                    volume=900.0,
                    day=7,
                    hour=10,
                    minute=0,
                )
            ]

        raise AssertionError(
            f"Unexpected ticker: {ticker}"
        )

    provider.get_bars.side_effect = (
        get_bars_side_effect
    )

    def get_previous_close_side_effect(
        ticker,
        trading_date=None,
    ):
        assert trading_date == current_day

        if ticker == "SPY":
            return [
                {
                    "c": 508.0,
                }
            ]

        if ticker == "QQQ":
            return [
                {
                    "c": 452.0,
                }
            ]

        raise AssertionError(
            f"Unexpected previous close ticker: "
            f"{ticker}"
        )

    provider.get_previous_close.side_effect = (
        get_previous_close_side_effect
    )

    builder = LiveMarketContextBuilder(
        provider=provider,
        lookback_days=2,
    )

    context = builder.build(
        ticker="AAPL",
        timeframe_minutes=1,
        trading_date=current_day,
    )

    assert context.volume is not None
    assert context.index is not None

    assert (
        context.volume.current_volume
        == 300.0
    )

    assert (
        context.volume.average_volume_same_window
        == 150.0
    )

    assert (
        context.volume.previous_window_volume
        == 200.0
    )

    assert (
        context.index.market_trend
        == 0
    )

    assert (
        context.index.spy_above_vwap
        is True
    )

    assert (
        context.index.qqq_above_vwap
        is False
    )


def test_volume_context_uses_same_time_window() -> None:
    provider = Mock()

    current_day = date(
        2026,
        8,
        7,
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
                    close=100.0,
                    vwap=100.0,
                    volume=400.0,
                    day=7,
                    hour=10,
                    minute=0,
                ),
                build_bar(
                    close=101.0,
                    vwap=100.5,
                    volume=800.0,
                    day=7,
                    hour=10,
                    minute=1,
                ),
            ]

        if start_date == date(
            2026,
            8,
            6,
        ):
            return [
                build_bar(
                    close=100.0,
                    vwap=100.0,
                    volume=100.0,
                    day=6,
                    hour=10,
                    minute=0,
                ),
                build_bar(
                    close=101.0,
                    vwap=100.5,
                    volume=200.0,
                    day=6,
                    hour=10,
                    minute=1,
                ),
            ]

        return [
            build_bar(
                close=100.0,
                vwap=100.0,
                volume=150.0,
                day=start_date.day,
                hour=10,
                minute=0,
            ),
            build_bar(
                close=101.0,
                vwap=100.5,
                volume=300.0,
                day=start_date.day,
                hour=10,
                minute=1,
            ),
        ]

    provider.get_bars.side_effect = (
        get_bars_side_effect
    )

    builder = LiveMarketContextBuilder(
        provider=provider,
        lookback_days=2,
    )

    context = builder._build_volume_context(
        ticker="AAPL",
        timeframe_minutes=1,
        trading_date=current_day,
    )

    assert context.current_volume == 800.0

    assert (
        context.previous_window_volume
        == 400.0
    )

    assert (
        context.average_volume_same_window
        == 250.0
    )


def test_volume_context_matches_historical_timestamp_not_index() -> None:
    provider = Mock()

    current_day = date(
        2026,
        8,
        7,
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
                    close=100.0,
                    vwap=100.0,
                    volume=400.0,
                    day=7,
                    hour=10,
                    minute=0,
                ),
                build_bar(
                    close=101.0,
                    vwap=100.5,
                    volume=800.0,
                    day=7,
                    hour=10,
                    minute=5,
                ),
            ]

        if start_date == date(
            2026,
            8,
            6,
        ):
            return [
                build_bar(
                    close=99.0,
                    vwap=99.0,
                    volume=999.0,
                    day=6,
                    hour=9,
                    minute=30,
                ),
                build_bar(
                    close=99.5,
                    vwap=99.5,
                    volume=999.0,
                    day=6,
                    hour=9,
                    minute=45,
                ),
                build_bar(
                    close=100.0,
                    vwap=100.0,
                    volume=200.0,
                    day=6,
                    hour=10,
                    minute=5,
                ),
            ]

        if start_date == date(
            2026,
            8,
            5,
        ):
            return [
                build_bar(
                    close=100.0,
                    vwap=100.0,
                    volume=300.0,
                    day=5,
                    hour=10,
                    minute=5,
                )
            ]

        return []

    provider.get_bars.side_effect = (
        get_bars_side_effect
    )

    builder = LiveMarketContextBuilder(
        provider=provider,
        lookback_days=2,
    )

    context = builder._build_volume_context(
        ticker="AAPL",
        timeframe_minutes=1,
        trading_date=current_day,
    )

    assert context.current_volume == 800.0

    assert (
        context.average_volume_same_window
        == 250.0
    )


def test_missing_historical_same_minute_counts_as_zero() -> None:
    provider = Mock()

    current_day = date(
        2026,
        8,
        7,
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
                    close=100.0,
                    vwap=100.0,
                    volume=400.0,
                    day=7,
                    hour=10,
                    minute=4,
                ),
                build_bar(
                    close=101.0,
                    vwap=100.5,
                    volume=800.0,
                    day=7,
                    hour=10,
                    minute=5,
                ),
            ]

        if start_date == date(
            2026,
            8,
            6,
        ):
            return [
                build_bar(
                    close=100.0,
                    vwap=100.0,
                    volume=150.0,
                    day=6,
                    hour=10,
                    minute=4,
                ),
                build_bar(
                    close=101.0,
                    vwap=100.5,
                    volume=200.0,
                    day=6,
                    hour=10,
                    minute=5,
                ),
            ]

        if start_date == date(
            2026,
            8,
            5,
        ):
            return [
                build_bar(
                    close=100.0,
                    vwap=100.0,
                    volume=999.0,
                    day=5,
                    hour=10,
                    minute=4,
                )
            ]

        return []

    provider.get_bars.side_effect = (
        get_bars_side_effect
    )

    builder = LiveMarketContextBuilder(
        provider=provider,
        lookback_days=2,
    )

    context = builder._build_volume_context(
        ticker="AAPL",
        timeframe_minutes=1,
        trading_date=current_day,
    )

    assert context.current_volume == 800.0

    assert (
        context.average_volume_same_window
        == 100.0
    )


def test_volume_context_does_not_use_cumulative_volume() -> None:
    provider = Mock()

    current_day = date(
        2026,
        8,
        7,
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
                    close=100.0,
                    vwap=100.0,
                    volume=1_000.0,
                    day=7,
                    hour=10,
                    minute=0,
                ),
                build_bar(
                    close=101.0,
                    vwap=100.5,
                    volume=2_000.0,
                    day=7,
                    hour=10,
                    minute=1,
                ),
                build_bar(
                    close=102.0,
                    vwap=101.0,
                    volume=3_000.0,
                    day=7,
                    hour=10,
                    minute=2,
                ),
            ]

        return [
            build_bar(
                close=100.0,
                vwap=100.0,
                volume=500.0,
                day=start_date.day,
                hour=10,
                minute=0,
            ),
            build_bar(
                close=101.0,
                vwap=100.5,
                volume=1_000.0,
                day=start_date.day,
                hour=10,
                minute=1,
            ),
            build_bar(
                close=102.0,
                vwap=101.0,
                volume=1_500.0,
                day=start_date.day,
                hour=10,
                minute=2,
            ),
        ]

    provider.get_bars.side_effect = (
        get_bars_side_effect
    )

    builder = LiveMarketContextBuilder(
        provider=provider,
        lookback_days=2,
    )

    context = builder._build_volume_context(
        ticker="AAPL",
        timeframe_minutes=1,
        trading_date=current_day,
    )

    assert (
        context.current_volume
        == 3_000.0
    )

    assert (
        context.previous_window_volume
        == 2_000.0
    )

    assert (
        context.current_volume
        != 6_000.0
    )


def test_rejects_stale_current_volume_window() -> None:
    provider = Mock()

    current_day = date(
        2026,
        8,
        7,
    )

    provider.get_bars.return_value = [
        build_bar(
            close=100.0,
            vwap=100.0,
            volume=500.0,
            day=7,
            hour=10,
            minute=0,
        )
    ]

    builder = LiveMarketContextBuilder(
        provider=provider,
        lookback_days=2,
    )

    as_of = datetime(
        2026,
        8,
        7,
        10,
        10,
        tzinfo=NEW_YORK,
    )

    with pytest.raises(
        ValueError,
        match=(
            "stale"
            "|current window"
            "|current volume"
            "|No completed volume window activity"
        ),
    ):
        builder._build_volume_context(
            ticker="AAPL",
            timeframe_minutes=1,
            trading_date=current_day,
            as_of=as_of,
        )


def test_index_previous_close_uses_trading_date() -> None:
    provider = Mock()

    current_day = date(
        2026,
        8,
        7,
    )

    provider.get_bars.return_value = [
        build_bar(
            close=510.0,
            vwap=509.0,
            volume=1000.0,
            day=7,
            hour=10,
            minute=0,
        )
    ]

    provider.get_previous_close.return_value = [
        {
            "c": 508.0,
        }
    ]

    builder = LiveMarketContextBuilder(
        provider=provider,
        lookback_days=2,
    )

    state = builder._index_state(
        ticker="SPY",
        timeframe_minutes=1,
        trading_date=current_day,
    )

    provider.get_previous_close.assert_called_once_with(
        ticker="SPY",
        trading_date=current_day,
    )

    assert state["trend"] == 1
    assert state["above_vwap"] is True


def test_rejects_missing_current_bars() -> None:
    provider = Mock()

    provider.get_bars.return_value = []

    builder = LiveMarketContextBuilder(
        provider=provider,
        lookback_days=2,
    )

    with pytest.raises(
        ValueError,
        match="No current bars",
    ):
        builder.build(
            ticker="AAPL",
            timeframe_minutes=1,
            trading_date=date(
                2026,
                8,
                7,
            ),
        )


def test_rejects_invalid_lookback() -> None:
    with pytest.raises(
        ValueError,
        match=(
            "lookback_days must be at least one"
        ),
    ):
        LiveMarketContextBuilder(
            lookback_days=0,
        )
        