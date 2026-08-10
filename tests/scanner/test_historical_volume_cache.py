from __future__ import annotations

from datetime import date, datetime
from unittest.mock import Mock
from zoneinfo import ZoneInfo

import pytest

from scanner.historical_volume_cache import (
    HistoricalVolumeBaselineCache,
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
) -> dict:
    return {
        "o": 100.0,
        "h": 101.0,
        "l": 99.0,
        "c": 100.0,
        "v": volume,
        "vw": 100.0,
        "t": timestamp_ms(
            day=day,
            hour=hour,
            minute=minute,
        ),
    }


def test_warm_ticker_uses_one_historical_request() -> None:
    provider = Mock()

    provider.get_bars.return_value = [
        build_bar(
            day=6,
            hour=9,
            minute=30,
            volume=100.0,
        ),
        build_bar(
            day=5,
            hour=9,
            minute=30,
            volume=200.0,
        ),
    ]

    cache = HistoricalVolumeBaselineCache(
        provider=provider,
        lookback_days=2,
    )

    cache.warm_ticker(
        ticker="AAPL",
        timeframe_minutes=1,
        trading_date=date(
            2026,
            8,
            7,
        ),
    )

    assert (
        provider.get_bars.call_count
        == 1
    )


def test_average_volume_uses_cached_data() -> None:
    provider = Mock()

    provider.get_bars.return_value = [
        build_bar(
            day=6,
            hour=9,
            minute=30,
            volume=100.0,
        ),
        build_bar(
            day=5,
            hour=9,
            minute=30,
            volume=300.0,
        ),
    ]

    cache = HistoricalVolumeBaselineCache(
        provider=provider,
        lookback_days=2,
    )

    cache.warm_ticker(
        ticker="AAPL",
        timeframe_minutes=1,
        trading_date=date(
            2026,
            8,
            7,
        ),
    )

    before = provider.get_bars.call_count

    result = cache.average_volume(
        ticker="AAPL",
        timeframe_minutes=1,
        hour=9,
        minute=30,
    )

    after = provider.get_bars.call_count

    assert result == 200.0
    assert before == after


def test_missing_minute_counts_as_zero() -> None:
    provider = Mock()

    provider.get_bars.return_value = [
        build_bar(
            day=6,
            hour=9,
            minute=30,
            volume=200.0,
        ),
        build_bar(
            day=5,
            hour=9,
            minute=29,
            volume=999.0,
        ),
    ]

    cache = HistoricalVolumeBaselineCache(
        provider=provider,
        lookback_days=2,
    )

    cache.warm_ticker(
        ticker="AAPL",
        timeframe_minutes=1,
        trading_date=date(
            2026,
            8,
            7,
        ),
    )

    result = cache.average_volume(
        ticker="AAPL",
        timeframe_minutes=1,
        hour=9,
        minute=30,
    )

    assert result == 100.0


def test_cache_does_not_keep_raw_bars() -> None:
    provider = Mock()

    provider.get_bars.return_value = [
        build_bar(
            day=6,
            hour=9,
            minute=30,
            volume=100.0,
        ),
        build_bar(
            day=5,
            hour=9,
            minute=30,
            volume=200.0,
        ),
    ]

    cache = HistoricalVolumeBaselineCache(
        provider=provider,
        lookback_days=2,
    )

    cache.warm_ticker(
        ticker="AAPL",
        timeframe_minutes=1,
        trading_date=date(
            2026,
            8,
            7,
        ),
    )

    assert not hasattr(
        cache,
        "_raw_bars",
    )


def test_rewarming_ticker_replaces_existing_baseline() -> None:
    provider = Mock()

    provider.get_bars.return_value = [
        build_bar(
            day=6,
            hour=9,
            minute=30,
            volume=100.0,
        ),
        build_bar(
            day=5,
            hour=9,
            minute=30,
            volume=300.0,
        ),
    ]

    cache = HistoricalVolumeBaselineCache(
        provider=provider,
        lookback_days=2,
    )

    cache.warm_ticker(
        ticker="AAPL",
        timeframe_minutes=1,
        trading_date=date(
            2026,
            8,
            7,
        ),
    )

    assert (
        cache.average_volume(
            ticker="AAPL",
            timeframe_minutes=1,
            hour=9,
            minute=30,
        )
        == 200.0
    )

    provider.get_bars.return_value = [
        build_bar(
            day=6,
            hour=9,
            minute=30,
            volume=400.0,
        ),
        build_bar(
            day=5,
            hour=9,
            minute=30,
            volume=600.0,
        ),
    ]

    cache.warm_ticker(
        ticker="AAPL",
        timeframe_minutes=1,
        trading_date=date(
            2026,
            8,
            7,
        ),
    )

    assert (
        cache.average_volume(
            ticker="AAPL",
            timeframe_minutes=1,
            hour=9,
            minute=30,
        )
        == 500.0
    )


def test_unwarmed_ticker_is_rejected() -> None:
    cache = HistoricalVolumeBaselineCache(
        provider=Mock(),
        lookback_days=10,
    )

    with pytest.raises(
        ValueError,
        match="not warmed",
    ):
        cache.average_volume(
            ticker="AAPL",
            timeframe_minutes=1,
            hour=9,
            minute=30,
        )


def test_invalid_lookback_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match=(
            "lookback_days must be at least one"
        ),
    ):
        HistoricalVolumeBaselineCache(
            provider=Mock(),
            lookback_days=0,
        )
        