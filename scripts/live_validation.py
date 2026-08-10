from __future__ import annotations

from datetime import date, datetime
from typing import Any

from config.home_list import HOME_LIST
from providers.market_provider import MarketProvider
from scanner.live_context_builder import (
    LiveMarketContextBuilder,
    NoCurrentWindowActivityError,
    NoHistoricalVolumeBaselineError,
)
from scanner.scanner_engine import MarketScanner


class CachedMarketProvider:
    def __init__(self) -> None:
        self.provider = MarketProvider()

        self._bars_cache: dict[
            tuple[
                str,
                int,
                date | datetime,
                date | datetime,
            ],
            list[dict[str, Any]],
        ] = {}

        self._previous_close_cache: dict[
            tuple[
                str,
                date | None,
            ],
            list[dict[str, Any]],
        ] = {}

    def get_bars(
        self,
        ticker: str,
        timeframe_minutes: int,
        start_date: date | datetime,
        end_date: date | datetime,
    ) -> list[dict[str, Any]]:
        key = (
            ticker.upper(),
            timeframe_minutes,
            start_date,
            end_date,
        )

        if key not in self._bars_cache:
            self._bars_cache[key] = (
                self.provider.get_bars(
                    ticker=ticker,
                    timeframe_minutes=(
                        timeframe_minutes
                    ),
                    start_date=start_date,
                    end_date=end_date,
                )
            )

        return self._bars_cache[key]

    def get_previous_close(
        self,
        ticker: str,
        trading_date: date | None = None,
    ) -> list[dict[str, Any]]:
        key = (
            ticker.upper(),
            trading_date,
        )

        if key not in self._previous_close_cache:
            self._previous_close_cache[key] = (
                self.provider.get_previous_close(
                    ticker=ticker,
                    trading_date=trading_date,
                )
            )

        return self._previous_close_cache[key]


def safe_ratio(
    numerator: float,
    denominator: float | None,
) -> float | None:
    if (
        denominator is None
        or denominator <= 0
    ):
        return None

    return (
        numerator
        / denominator
    )


def main() -> int:
    trading_date = date.today()
    timeframe_minutes = 1

    provider = CachedMarketProvider()

    builder = LiveMarketContextBuilder(
        provider=provider,
        lookback_days=10,
    )

    scanner = MarketScanner(
        provider=provider,
        home_list=HOME_LIST,
    )

    active_count = 0
    no_activity_count = 0
    no_baseline_count = 0
    failed_count = 0

    failures: list[
        tuple[
            str,
            str,
            str,
        ]
    ] = []

    print(
        "IDB PRIME - LIVE HOME LIST VALIDATION"
    )
    print(
        f"TRADING_DATE: {trading_date.isoformat()}"
    )
    print(
        f"TIMEFRAME: {timeframe_minutes}m"
    )
    print(
        f"HOME_LIST_COUNT: {len(HOME_LIST)}"
    )
    print("=" * 120)

    for position, ticker in enumerate(
        HOME_LIST,
        start=1,
    ):
        try:
            context = builder.build(
                ticker=ticker,
                timeframe_minutes=(
                    timeframe_minutes
                ),
                trading_date=trading_date,
            )

            result = scanner.scan_ticker(
                ticker=ticker,
                timeframe_minutes=(
                    timeframe_minutes
                ),
                start_date=trading_date,
                end_date=trading_date,
                context=context,
            )

            if (
                context.volume is None
                or context.index is None
            ):
                raise RuntimeError(
                    "Required market context "
                    "is unavailable"
                )

            rvol = safe_ratio(
                context.volume.current_volume,
                context.volume
                .average_volume_same_window,
            )

            acceleration = safe_ratio(
                context.volume.current_volume,
                context.volume
                .previous_window_volume,
            )

            if result.price <= 0:
                raise ValueError(
                    "Invalid result price"
                )

            if result.vwap is None:
                raise ValueError(
                    "Active session VWAP "
                    "is unavailable"
                )

            if rvol is None:
                raise RuntimeError(
                    "RVOL calculation unavailable"
                )

            print(
                f"[{position:02d}/"
                f"{len(HOME_LIST):02d}] "
                f"{ticker:<6} "
                f"ACTIVE "
                f"price={result.price:.4f} "
                f"change="
                f"{result.change_percent:+.4f}% "
                f"vwap={result.vwap:.4f} "
                f"rvol={rvol:.3f} "
                f"accel="
                f"{acceleration:.3f} "
                if acceleration is not None
                else (
                    f"[{position:02d}/"
                    f"{len(HOME_LIST):02d}] "
                    f"{ticker:<6} "
                    f"ACTIVE "
                    f"price={result.price:.4f} "
                    f"change="
                    f"{result.change_percent:+.4f}% "
                    f"vwap={result.vwap:.4f} "
                    f"rvol={rvol:.3f} "
                    f"accel=N/A "
                ),
                end="",
            )

            print(
                f"market="
                f"{context.index.market_trend:+d} "
                f"spy_vwap="
                f"{context.index.spy_above_vwap} "
                f"qqq_vwap="
                f"{context.index.qqq_above_vwap} "
                f"score={result.score:.2f} "
                f"status={result.status.value}"
            )

            active_count += 1

        except NoCurrentWindowActivityError:
            no_activity_count += 1

            print(
                f"[{position:02d}/"
                f"{len(HOME_LIST):02d}] "
                f"{ticker:<6} "
                f"NO_CURRENT_WINDOW_ACTIVITY "
                f"signal=BLOCKED"
            )

        except NoHistoricalVolumeBaselineError:
            no_baseline_count += 1

            print(
                f"[{position:02d}/"
                f"{len(HOME_LIST):02d}] "
                f"{ticker:<6} "
                f"NO_HISTORICAL_VOLUME_BASELINE "
                f"signal=BLOCKED"
            )

        except Exception as error:
            failed_count += 1

            error_type = (
                type(error).__name__
            )

            error_text = str(
                error
            )

            failures.append(
                (
                    ticker,
                    error_type,
                    error_text,
                )
            )

            print(
                f"[{position:02d}/"
                f"{len(HOME_LIST):02d}] "
                f"{ticker:<6} "
                f"FAILED "
                f"{error_type}: "
                f"{error_text}"
            )

    accounted_for = (
        active_count
        + no_activity_count
        + no_baseline_count
        + failed_count
    )

    print("=" * 120)
    print(
        "VALIDATION SUMMARY"
    )
    print(
        f"ACTIVE: {active_count}"
    )
    print(
        f"NO_CURRENT_WINDOW_ACTIVITY: "
        f"{no_activity_count}"
    )
    print(
        f"NO_HISTORICAL_VOLUME_BASELINE: "
        f"{no_baseline_count}"
    )
    print(
        f"SYSTEM_FAILURES: {failed_count}"
    )
    print(
        f"ACCOUNTED_FOR: "
        f"{accounted_for}/{len(HOME_LIST)}"
    )

    if failures:
        print(
            "\nSYSTEM FAILURE DETAILS"
        )

        for (
            ticker,
            error_type,
            error_text,
        ) in failures:
            print(
                f"- {ticker}: "
                f"{error_type}: "
                f"{error_text}"
            )

    if (
        failed_count == 0
        and accounted_for == len(HOME_LIST)
    ):
        print(
            "\nLIVE SYSTEM VALIDATION: PASSED"
        )
        return 0

    print(
        "\nLIVE SYSTEM VALIDATION: FAILED"
    )

    return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
    