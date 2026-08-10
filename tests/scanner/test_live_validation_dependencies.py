from __future__ import annotations

from unittest.mock import Mock

from scanner.historical_volume_cache import (
    HistoricalVolumeBaselineCache,
)


def test_live_validation_accepts_shared_volume_cache() -> None:
    from scripts.live_validation import (
        run_live_validation,
    )

    provider = Mock()

    volume_cache = Mock(
        spec=HistoricalVolumeBaselineCache
    )

    result = run_live_validation(
        provider=provider,
        volume_cache=volume_cache,
        home_list=[],
    )

    assert result == 0


def test_cached_market_provider_can_wrap_shared_provider() -> None:
    from scripts.live_validation import (
        CachedMarketProvider,
    )

    provider = Mock()

    provider.get_bars.return_value = [
        {
            "c": 100.0,
        }
    ]

    cached = CachedMarketProvider(
        provider=provider,
    )

    first = cached.get_bars(
        ticker="AAPL",
        timeframe_minutes=1,
        start_date=None,
        end_date=None,
    )

    second = cached.get_bars(
        ticker="AAPL",
        timeframe_minutes=1,
        start_date=None,
        end_date=None,
    )

    assert first == second

    assert (
        provider.get_bars.call_count
        == 1
    )


def test_each_validation_run_can_use_fresh_request_cache() -> None:
    from scripts.live_validation import (
        CachedMarketProvider,
    )

    provider = Mock()

    provider.get_bars.side_effect = [
        [
            {
                "c": 100.0,
            }
        ],
        [
            {
                "c": 101.0,
            }
        ],
    ]

    first_run_provider = CachedMarketProvider(
        provider=provider,
    )

    second_run_provider = CachedMarketProvider(
        provider=provider,
    )

    first = first_run_provider.get_bars(
        ticker="AAPL",
        timeframe_minutes=1,
        start_date=None,
        end_date=None,
    )

    second = second_run_provider.get_bars(
        ticker="AAPL",
        timeframe_minutes=1,
        start_date=None,
        end_date=None,
    )

    assert first[0]["c"] == 100.0
    assert second[0]["c"] == 101.0

    assert (
        provider.get_bars.call_count
        == 2
    )
    