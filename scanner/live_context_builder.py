from __future__ import annotations

from datetime import date, timedelta
from statistics import mean
from typing import Any

from providers.market_provider import MarketProvider
from scanner.context import (
    IndexContext,
    MarketContext,
    VolumeContext,
)
from scanner.session_vwap import (
    calculate_active_session_vwap,
)


class LiveMarketContextBuilder:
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

    def build(
        self,
        ticker: str,
        timeframe_minutes: int,
        trading_date: date,
    ) -> MarketContext:
        volume_context = (
            self._build_volume_context(
                ticker=ticker,
                timeframe_minutes=(
                    timeframe_minutes
                ),
                trading_date=trading_date,
            )
        )

        index_context = (
            self._build_index_context(
                timeframe_minutes=(
                    timeframe_minutes
                ),
                trading_date=trading_date,
            )
        )

        return MarketContext(
            volume=volume_context,
            index=index_context,
        )

    def _build_volume_context(
        self,
        ticker: str,
        timeframe_minutes: int,
        trading_date: date,
    ) -> VolumeContext:
        current_bars = (
            self.provider.get_bars(
                ticker=ticker,
                timeframe_minutes=(
                    timeframe_minutes
                ),
                start_date=trading_date,
                end_date=trading_date,
            )
        )

        if not current_bars:
            raise ValueError(
                f"No current bars for {ticker}"
            )

        current_bar = current_bars[-1]

        current_volume = float(
            current_bar.get(
                "v",
                0.0,
            )
        )

        if current_volume <= 0:
            raise ValueError(
                f"Invalid current volume for {ticker}"
            )

        previous_window_volume = None

        if len(current_bars) >= 2:
            previous_window_volume = float(
                current_bars[-2].get(
                    "v",
                    0.0,
                )
            )

            if previous_window_volume <= 0:
                previous_window_volume = None

        current_window_index = (
            len(current_bars)
            - 1
        )

        historical_volumes = (
            self._historical_same_window_volumes(
                ticker=ticker,
                timeframe_minutes=(
                    timeframe_minutes
                ),
                trading_date=trading_date,
                current_window_index=(
                    current_window_index
                ),
            )
        )

        if not historical_volumes:
            raise ValueError(
                f"No historical volume window "
                f"available for {ticker}"
            )

        average_volume_same_window = mean(
            historical_volumes
        )

        if average_volume_same_window <= 0:
            raise ValueError(
                "average_volume_same_window "
                "must be greater than zero"
            )

        return VolumeContext(
            current_volume=current_volume,
            average_volume_same_window=(
                average_volume_same_window
            ),
            previous_window_volume=(
                previous_window_volume
            ),
        )

    def _historical_same_window_volumes(
        self,
        ticker: str,
        timeframe_minutes: int,
        trading_date: date,
        current_window_index: int,
    ) -> list[float]:
        volumes: list[float] = []

        candidate_date = (
            trading_date
            - timedelta(days=1)
        )

        maximum_calendar_days = (
            self.lookback_days * 3
        )

        checked_days = 0

        while (
            len(volumes)
            < self.lookback_days
            and checked_days
            < maximum_calendar_days
        ):
            checked_days += 1

            if candidate_date.weekday() < 5:
                bars = (
                    self.provider.get_bars(
                        ticker=ticker,
                        timeframe_minutes=(
                            timeframe_minutes
                        ),
                        start_date=(
                            candidate_date
                        ),
                        end_date=(
                            candidate_date
                        ),
                    )
                )

                if (
                    bars
                    and len(bars)
                    > current_window_index
                ):
                    comparable_bar = bars[
                        current_window_index
                    ]

                    volume = float(
                        comparable_bar.get(
                            "v",
                            0.0,
                        )
                    )

                    if volume > 0:
                        volumes.append(
                            volume
                        )

            candidate_date -= timedelta(
                days=1
            )

        return volumes

    def _build_index_context(
        self,
        timeframe_minutes: int,
        trading_date: date,
    ) -> IndexContext:
        spy_state = self._index_state(
            ticker="SPY",
            timeframe_minutes=(
                timeframe_minutes
            ),
            trading_date=trading_date,
        )

        qqq_state = self._index_state(
            ticker="QQQ",
            timeframe_minutes=(
                timeframe_minutes
            ),
            trading_date=trading_date,
        )

        market_trend = (
            spy_state["trend"]
            + qqq_state["trend"]
        )

        return IndexContext(
            market_trend=market_trend,
            spy_above_vwap=(
                spy_state["above_vwap"]
            ),
            qqq_above_vwap=(
                qqq_state["above_vwap"]
            ),
        )

    def _index_state(
        self,
        ticker: str,
        timeframe_minutes: int,
        trading_date: date,
    ) -> dict[str, Any]:
        bars = self.provider.get_bars(
            ticker=ticker,
            timeframe_minutes=(
                timeframe_minutes
            ),
            start_date=trading_date,
            end_date=trading_date,
        )

        if not bars:
            raise ValueError(
                f"No bars returned for {ticker}"
            )

        previous_close_rows = (
            self.provider.get_previous_close(
                ticker=ticker,
                trading_date=trading_date,
            )
        )

        if not previous_close_rows:
            raise ValueError(
                f"No previous close for {ticker}"
            )

        latest_bar = bars[-1]

        price = float(
            latest_bar["c"]
        )

        vwap = (
            calculate_active_session_vwap(
                bars
            )
        )

        previous_close = float(
            previous_close_rows[0]["c"]
        )

        if (
            price <= 0
            or vwap <= 0
            or previous_close <= 0
        ):
            raise ValueError(
                f"Invalid index data for {ticker}"
            )

        if price > previous_close:
            trend = 1
        elif price < previous_close:
            trend = -1
        else:
            trend = 0

        return {
            "trend": trend,
            "above_vwap": (
                price >= vwap
            ),
            "price": price,
            "vwap": vwap,
            "previous_close": (
                previous_close
            ),
        }
        