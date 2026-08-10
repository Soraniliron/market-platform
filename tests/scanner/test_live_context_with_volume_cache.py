from __future__ import annotations

from datetime import date, datetime
from unittest.mock import Mock
from zoneinfo import ZoneInfo

from scanner.historical_volume_cache import (
    HistoricalVolumeBaselineCache,
)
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


def test_builder_uses_warmed_volume_cache() -> None:
    provider = Mock()

    trading_date = date(
        2026,
        8,
        7,
    )

    provider.get_bars.return_value = [
        build_bar(
            day=7,
            hour=10,
            minute=0,
            volume=800.0,
        ),
        build_bar(
            day=7,
            hour=10,
            minute=1,
            volume=1_000.0,
        ),
    ]

    volume_cache = Mock(
        spec=HistoricalVolumeBaselineCache
    )

    volume_cache.average_volume.return_value = (
        500.0
    )

    builder = LiveMarketContextBuilder(
        provider=provider,
        lookback_days=10,
        volume_cache=volume_cache,
    )

    context = builder._build_volume_context(
        ticker="AAPL",
        timeframe_minutes=1,
        trading_date=trading_date,
    )

    assert context.current_volume == 1_000.0

    assert (
        context.previous_window_volume
        == 800.0
    )

    assert (
        context.average_volume_same_window
        == 500.0
    )

    volume_cache.average_volume.assert_called_once_with(
        ticker="AAPL",
        timeframe_minutes=1,
        hour=10,
        minute=1,
    )

    assert provider.get_bars.call_count == 1


def test_builder_without_cache_keeps_existing_behavior() -> None:
    provider = Mock()

    trading_date = date(
        2026,
        8,
        7,
    )

    current_bars = [
        build_bar(
            day=7,
            hour=10,
            minute=0,
            volume=800.0,
        ),
        build_bar(
            day=7,
            hour=10,
            minute=1,
            volume=1_000.0,
        ),
    ]

    historical_bars = [
        build_bar(
            day=6,
            hour=10,
            minute=1,
            volume=400.0,
        )
    ]

    def get_bars_side_effect(
        ticker,
        timeframe_minutes,
        start_date,
        end_date,
    ):
        if start_date == trading_date:
            return current_bars

        return historical_bars

    provider.get_bars.side_effect = (
        get_bars_side_effect
    )

    builder = LiveMarketContextBuilder(
        provider=provider,
        lookback_days=1,
    )

    context = builder._build_volume_context(
        ticker="AAPL",
        timeframe_minutes=1,
        trading_date=trading_date,
    )

    assert context.current_volume == 1_000.0

    assert (
        context.average_volume_same_window
        == 400.0
    )
    