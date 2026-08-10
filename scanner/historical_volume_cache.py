from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta
from statistics import mean
from typing import Any
from zoneinfo import ZoneInfo

from providers.market_provider import MarketProvider


NEW_YORK = ZoneInfo(
    "America/New_York"
)

UTC = ZoneInfo(
    "UTC"
)


class HistoricalVolumeBaselineCache:
    def __init__(
        self,
        provider: MarketProvider | None = None,
        lookback_days: int = 10,
    ) -> None:
        if lookback_days < 1:
            raise ValueError(
                "lookback_days must be at least one"
            )

        self.provider = (
            provider
            or MarketProvider()
        )

        self.lookback_days = lookback_days

        self._baselines: dict[
            tuple[
                str,
                int,
            ],
            dict[
                tuple[int, int],
                float,
            ],
        ] = {}

    def warm_ticker(
        self,
        ticker: str,
        timeframe_minutes: int,
        trading_date: date,
    ) -> None:
        if timeframe_minutes <= 0:
            raise ValueError(
                "timeframe_minutes must be "
                "greater than zero"
            )

        normalized_ticker = ticker.upper()

        calendar_lookback_days = (
            self.lookback_days * 4
        )

        start_date = (
            trading_date
            - timedelta(
                days=calendar_lookback_days
            )
        )

        end_date = (
            trading_date
            - timedelta(days=1)
        )

        bars = self.provider.get_bars(
            ticker=normalized_ticker,
            timeframe_minutes=(
                timeframe_minutes
            ),
            start_date=start_date,
            end_date=end_date,
        )

        daily_volume_map: dict[
            date,
            dict[
                tuple[int, int],
                float,
            ],
        ] = defaultdict(
            dict
        )

        for bar in bars:
            timestamp = bar.get(
                "t"
            )

            if timestamp is None:
                continue

            bar_datetime = (
                datetime.fromtimestamp(
                    float(timestamp) / 1000.0,
                    tz=UTC,
                ).astimezone(
                    NEW_YORK
                )
            )

            bar_date = (
                bar_datetime.date()
            )

            if bar_date >= trading_date:
                continue

            minute_key = (
                bar_datetime.hour,
                bar_datetime.minute,
            )

            volume = float(
                bar.get(
                    "v",
                    0.0,
                )
            )

            daily_volume_map[
                bar_date
            ][
                minute_key
            ] = max(
                volume,
                0.0,
            )

        available_dates = sorted(
            daily_volume_map.keys(),
            reverse=True,
        )

        selected_dates = (
            available_dates[
                :self.lookback_days
            ]
        )

        if not selected_dates:
            raise ValueError(
                f"No historical volume data "
                f"available for "
                f"{normalized_ticker}"
            )

        minute_keys: set[
            tuple[int, int]
        ] = set()

        for historical_date in selected_dates:
            minute_keys.update(
                daily_volume_map[
                    historical_date
                ].keys()
            )

        baseline: dict[
            tuple[int, int],
            float,
        ] = {}

        for minute_key in minute_keys:
            samples = [
                daily_volume_map[
                    historical_date
                ].get(
                    minute_key,
                    0.0,
                )
                for historical_date
                in selected_dates
            ]

            baseline[
                minute_key
            ] = mean(
                samples
            )

        cache_key = (
            normalized_ticker,
            timeframe_minutes,
        )

        self._baselines[
            cache_key
        ] = baseline

    def average_volume(
        self,
        ticker: str,
        timeframe_minutes: int,
        hour: int,
        minute: int,
    ) -> float:
        normalized_ticker = (
            ticker.upper()
        )

        cache_key = (
            normalized_ticker,
            timeframe_minutes,
        )

        baseline = (
            self._baselines.get(
                cache_key
            )
        )

        if baseline is None:
            raise ValueError(
                f"Historical volume cache for "
                f"{normalized_ticker} "
                f"is not warmed"
            )

        minute_key = (
            hour,
            minute,
        )

        return float(
            baseline.get(
                minute_key,
                0.0,
            )
        )

    def is_warmed(
        self,
        ticker: str,
        timeframe_minutes: int,
    ) -> bool:
        cache_key = (
            ticker.upper(),
            timeframe_minutes,
        )

        return (
            cache_key
            in self._baselines
        )

    def clear(
        self,
        ticker: str | None = None,
        timeframe_minutes: int | None = None,
    ) -> None:
        if (
            ticker is None
            and timeframe_minutes is None
        ):
            self._baselines.clear()
            return

        normalized_ticker = (
            ticker.upper()
            if ticker is not None
            else None
        )

        keys_to_remove = [
            cache_key
            for cache_key
            in self._baselines
            if (
                (
                    normalized_ticker
                    is None
                    or cache_key[0]
                    == normalized_ticker
                )
                and (
                    timeframe_minutes
                    is None
                    or cache_key[1]
                    == timeframe_minutes
                )
            )
        ]

        for cache_key in keys_to_remove:
            del self._baselines[
                cache_key
            ]
            