from __future__ import annotations

from datetime import date
from unittest.mock import Mock

from scripts.live_schedule_runner import (
    warm_historical_volume_cache,
)


def test_warmup_warms_every_ticker() -> None:
    volume_cache = Mock()

    tickers = [
        "AAPL",
        "NVDA",
        "MSFT",
    ]

    warmed = warm_historical_volume_cache(
        volume_cache=volume_cache,
        tickers=tickers,
        timeframe_minutes=1,
        trading_date=date(
            2026,
            8,
            10,
        ),
        max_workers=2,
    )

    assert warmed == 3

    assert (
        volume_cache.warm_ticker.call_count
        == 3
    )

    volume_cache.warm_ticker.assert_any_call(
        ticker="AAPL",
        timeframe_minutes=1,
        trading_date=date(
            2026,
            8,
            10,
        ),
    )

    volume_cache.warm_ticker.assert_any_call(
        ticker="NVDA",
        timeframe_minutes=1,
        trading_date=date(
            2026,
            8,
            10,
        ),
    )

    volume_cache.warm_ticker.assert_any_call(
        ticker="MSFT",
        timeframe_minutes=1,
        trading_date=date(
            2026,
            8,
            10,
        ),
    )


def test_warmup_reports_failed_tickers() -> None:
    volume_cache = Mock()

    def warm_side_effect(
        ticker,
        timeframe_minutes,
        trading_date,
    ):
        if ticker == "AVGO":
            raise ConnectionError(
                "temporary provider failure"
            )

    volume_cache.warm_ticker.side_effect = (
        warm_side_effect
    )

    warmed = warm_historical_volume_cache(
        volume_cache=volume_cache,
        tickers=[
            "AAPL",
            "AVGO",
        ],
        timeframe_minutes=1,
        trading_date=date(
            2026,
            8,
            10,
        ),
        max_workers=2,
    )

    assert warmed == 1


def test_warmup_rejects_invalid_worker_count() -> None:
    volume_cache = Mock()

    try:
        warm_historical_volume_cache(
            volume_cache=volume_cache,
            tickers=["AAPL"],
            timeframe_minutes=1,
            trading_date=date(
                2026,
                8,
                10,
            ),
            max_workers=0,
        )
    except ValueError as error:
        assert (
            "max_workers must be at least one"
            in str(error)
        )
    else:
        raise AssertionError(
            "Expected ValueError"
        )
        