from __future__ import annotations

from datetime import (
    date,
    datetime,
    timedelta,
)
from statistics import mean
from typing import Any
from zoneinfo import ZoneInfo

from providers.market_provider import MarketProvider
from scanner.context import (
    IndexContext,
    MarketContext,
    VolumeContext,
)
from scanner.historical_volume_cache import (
    HistoricalVolumeBaselineCache,
)
from scanner.session_vwap import (
    calculate_active_session_vwap,
)


NEW_YORK = ZoneInfo(
    "America/New_York"
)

UTC = ZoneInfo(
    "UTC"
)


class NoCurrentWindowActivityError(
    ValueError
):
    pass


class NoHistoricalVolumeBaselineError(
    ValueError
):
    pass


class LiveMarketContextBuilder:
    def __init__(
        self,
        provider: MarketProvider | None = None,
        lookback_days: int = 10,
        volume_cache: (
            HistoricalVolumeBaselineCache
            | None
        ) = None,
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

        self.volume_cache = (
            volume_cache
        )

    def build(
        self,
        ticker: str,
        timeframe_minutes: int,
        trading_date: date,
        as_of: datetime | None = None,
    ) -> MarketContext:
        effective_as_of = as_of

        if (
            effective_as_of is None
            and trading_date == date.today()
        ):
            effective_as_of = datetime.now(
                NEW_YORK
            )

        volume_context = (
            self._build_volume_context(
                ticker=ticker,
                timeframe_minutes=(
                    timeframe_minutes
                ),
                trading_date=trading_date,
                as_of=effective_as_of,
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
        as_of: datetime | None = None,
    ) -> VolumeContext:
        if timeframe_minutes <= 0:
            raise ValueError(
                "timeframe_minutes must be "
                "greater than zero"
            )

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
            if as_of is not None:
                raise NoCurrentWindowActivityError(
                    f"No completed volume window "
                    f"activity for {ticker}"
                )

            raise ValueError(
                f"No current bars for {ticker}"
            )

        if as_of is not None:
            target_timestamp = (
                self._last_completed_window_start(
                    value=as_of,
                    timeframe_minutes=(
                        timeframe_minutes
                    ),
                )
            )

            current_volume = (
                self._find_volume_at_time(
                    bars=current_bars,
                    target_time=(
                        self._minute_key(
                            target_timestamp
                        )
                    ),
                )
            )

            if current_volume <= 0:
                raise NoCurrentWindowActivityError(
                    f"No completed volume window "
                    f"activity for {ticker}"
                )

        else:
            current_bar = current_bars[-1]

            target_timestamp = (
                self._bar_datetime(
                    current_bar
                )
            )

            current_volume = float(
                current_bar.get(
                    "v",
                    0.0,
                )
            )

            if current_volume <= 0:
                raise ValueError(
                    f"Invalid current volume "
                    f"for {ticker}"
                )

        previous_window_volume = (
            self._previous_window_volume(
                bars=current_bars,
                current_timestamp=(
                    target_timestamp
                ),
                timeframe_minutes=(
                    timeframe_minutes
                ),
            )
        )

        average_volume_same_window = (
            self._average_volume_same_window(
                ticker=ticker,
                timeframe_minutes=(
                    timeframe_minutes
                ),
                trading_date=trading_date,
                target_timestamp=(
                    target_timestamp
                ),
            )
        )

        if average_volume_same_window <= 0:
            raise NoHistoricalVolumeBaselineError(
                f"No positive historical volume "
                f"baseline available for {ticker}"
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

    def _average_volume_same_window(
        self,
        ticker: str,
        timeframe_minutes: int,
        trading_date: date,
        target_timestamp: datetime,
    ) -> float:
        if self.volume_cache is not None:
            local_timestamp = (
                target_timestamp.astimezone(
                    NEW_YORK
                )
            )

            return (
                self.volume_cache.average_volume(
                    ticker=ticker,
                    timeframe_minutes=(
                        timeframe_minutes
                    ),
                    hour=local_timestamp.hour,
                    minute=local_timestamp.minute,
                )
            )

        historical_volumes = (
            self._historical_same_window_volumes(
                ticker=ticker,
                timeframe_minutes=(
                    timeframe_minutes
                ),
                trading_date=trading_date,
                target_timestamp=(
                    target_timestamp
                ),
            )
        )

        if not historical_volumes:
            raise NoHistoricalVolumeBaselineError(
                f"No historical volume baseline "
                f"available for {ticker}"
            )

        return mean(
            historical_volumes
        )

    def _historical_same_window_volumes(
        self,
        ticker: str,
        timeframe_minutes: int,
        trading_date: date,
        target_timestamp: datetime,
    ) -> list[float]:
        volumes: list[float] = []

        target_time = (
            self._minute_key(
                target_timestamp
            )
        )

        candidate_date = (
            trading_date
            - timedelta(days=1)
        )

        maximum_calendar_days = (
            self.lookback_days * 4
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

                matched_volume = (
                    self._find_volume_at_time(
                        bars=bars,
                        target_time=(
                            target_time
                        ),
                    )
                )

                volumes.append(
                    matched_volume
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

    @staticmethod
    def _window_start(
        value: datetime,
        timeframe_minutes: int,
    ) -> datetime:
        if value.tzinfo is None:
            normalized = value.replace(
                tzinfo=NEW_YORK
            )
        else:
            normalized = value.astimezone(
                NEW_YORK
            )

        minute = (
            normalized.minute
            // timeframe_minutes
        ) * timeframe_minutes

        return normalized.replace(
            minute=minute,
            second=0,
            microsecond=0,
        )

    @classmethod
    def _last_completed_window_start(
        cls,
        value: datetime,
        timeframe_minutes: int,
    ) -> datetime:
        current_window_start = (
            cls._window_start(
                value=value,
                timeframe_minutes=(
                    timeframe_minutes
                ),
            )
        )

        return (
            current_window_start
            - timedelta(
                minutes=timeframe_minutes
            )
        )

    @staticmethod
    def _minute_key(
        value: datetime,
    ):
        return (
            value.astimezone(
                NEW_YORK
            )
            .time()
            .replace(
                second=0,
                microsecond=0,
            )
        )

    @staticmethod
    def _bar_datetime(
        bar: dict[str, Any],
    ) -> datetime:
        timestamp = bar.get("t")

        if timestamp is None:
            raise ValueError(
                "Bar timestamp is unavailable"
            )

        return datetime.fromtimestamp(
            float(timestamp) / 1000.0,
            tz=UTC,
        ).astimezone(
            NEW_YORK
        )

    @classmethod
    def _find_volume_at_time(
        cls,
        bars: list[dict[str, Any]],
        target_time,
    ) -> float:
        for bar in bars:
            bar_datetime = (
                cls._bar_datetime(
                    bar
                )
            )

            if (
                cls._minute_key(
                    bar_datetime
                )
                == target_time
            ):
                volume = float(
                    bar.get(
                        "v",
                        0.0,
                    )
                )

                return max(
                    volume,
                    0.0,
                )

        return 0.0

    @classmethod
    def _previous_window_volume(
        cls,
        bars: list[dict[str, Any]],
        current_timestamp: datetime,
        timeframe_minutes: int,
    ) -> float | None:
        previous_timestamp = (
            current_timestamp
            - timedelta(
                minutes=timeframe_minutes
            )
        )

        volume = cls._find_volume_at_time(
            bars=bars,
            target_time=(
                cls._minute_key(
                    previous_timestamp
                )
            ),
        )

        if volume <= 0:
            return None

        return volume
        