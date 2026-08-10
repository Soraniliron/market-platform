from __future__ import annotations

import time
from concurrent.futures import (
    ThreadPoolExecutor,
    as_completed,
)
from datetime import date, datetime
from time import perf_counter
from typing import Iterable
from zoneinfo import ZoneInfo

from config.home_list import HOME_LIST
from providers.market_provider import MarketProvider
from scanner.historical_volume_cache import (
    HistoricalVolumeBaselineCache,
)
from scripts.live_shadow_decision import (
    ShadowDecisionSnapshot,
    run_shadow_decision,
)
from scripts.live_validation import (
    run_live_validation,
)
from scripts.shadow_revalidation import (
    run_shadow_revalidation,
)


ISRAEL = ZoneInfo(
    "Asia/Jerusalem"
)


def current_stamp() -> str:
    return datetime.now(
        ISRAEL
    ).strftime(
        "%Y-%m-%d %H:%M:%S"
    )


def warm_historical_volume_cache(
    *,
    volume_cache: HistoricalVolumeBaselineCache,
    tickers: Iterable[str],
    timeframe_minutes: int,
    trading_date: date,
    max_workers: int = 5,
) -> int:
    if max_workers < 1:
        raise ValueError(
            "max_workers must be at least one"
        )

    normalized_tickers = [
        ticker.upper()
        for ticker in tickers
    ]

    warmed_count = 0

    def warm_one(
        ticker: str,
    ) -> str:
        volume_cache.warm_ticker(
            ticker=ticker,
            timeframe_minutes=(
                timeframe_minutes
            ),
            trading_date=trading_date,
        )

        return ticker

    with ThreadPoolExecutor(
        max_workers=max_workers,
    ) as executor:
        future_to_ticker = {
            executor.submit(
                warm_one,
                ticker,
            ): ticker
            for ticker in normalized_tickers
        }

        for future in as_completed(
            future_to_ticker
        ):
            ticker = (
                future_to_ticker[
                    future
                ]
            )

            try:
                future.result()

                warmed_count += 1

                print(
                    f"[CACHE] "
                    f"{ticker:<6} "
                    f"WARMED"
                )

            except Exception as error:
                print(
                    f"[CACHE] "
                    f"{ticker:<6} "
                    f"FAILED "
                    f"{type(error).__name__}: "
                    f"{error}"
                )

    return warmed_count


def print_schedule() -> None:
    print(
        "IDB PRIME - LIVE SCHEDULE RUNNER"
    )
    print(
        "MODE: SHADOW"
    )
    print(
        "TIMEZONE: Asia/Jerusalem"
    )
    print(
        "EMAIL: 17:00 SHADOW FINAL ONLY"
    )
    print(
        "RISK EXECUTION: DISABLED"
    )
    print(
        "BROKER EXECUTION: DISABLED"
    )
    print(
        "AUDIT FILE WRITE: DISABLED"
    )
    print()

    print(
        "TODAY'S AUTOMATIC JOBS"
    )
    print(
        "16:25 -> INITIAL_LIVE_VALIDATION"
    )
    print(
        "16:30 -> OPEN_MARKET_VALIDATION"
    )
    print(
        "16:45 -> TOP_3_SHADOW_VALIDATION"
    )
    print(
        "17:00 -> FINAL_SHADOW_DECISION + EMAIL"
    )
    print(
        "17:15 -> 17:00 TICKER REVALIDATION"
    )
    print(
        "17:30 -> 17:00 TICKER REVALIDATION"
    )
    print()


def main() -> int:
    print_schedule()

    trading_date = date.today()
    timeframe_minutes = 1

    shared_provider = MarketProvider()

    volume_cache = (
        HistoricalVolumeBaselineCache(
            provider=shared_provider,
            lookback_days=10,
        )
    )

    print(
        "=" * 100
    )
    print(
        f"[{current_stamp()}] "
        "HISTORICAL VOLUME CACHE WARMUP "
        "STARTED"
    )
    print(
        "=" * 100
    )

    warmup_started = perf_counter()

    warmed_count = (
        warm_historical_volume_cache(
            volume_cache=volume_cache,
            tickers=HOME_LIST,
            timeframe_minutes=(
                timeframe_minutes
            ),
            trading_date=trading_date,
            max_workers=5,
        )
    )

    warmup_seconds = (
        perf_counter()
        - warmup_started
    )

    print(
        "=" * 100
    )
    print(
        f"WARMED: "
        f"{warmed_count}/{len(HOME_LIST)}"
    )
    print(
        f"WARMUP_SECONDS: "
        f"{warmup_seconds:.2f}"
    )
    print(
        "=" * 100
    )
    print()

    executed: set[str] = set()

    final_snapshot: (
        ShadowDecisionSnapshot
        | None
    ) = None

    print(
        f"[{current_stamp()}] "
        "SYSTEM: RUNNING"
    )
    print(
        f"[{current_stamp()}] "
        "WAITING FOR SCHEDULE"
    )

    try:
        while True:
            now = datetime.now(
                ISRAEL
            )

            clock = now.strftime(
                "%H:%M"
            )

            job_key = (
                f"{now.date()}:{clock}"
            )

            if (
                clock == "16:25"
                and job_key not in executed
            ):
                print()
                print(
                    "=" * 100
                )
                print(
                    f"[{current_stamp()}] "
                    "STARTING: "
                    "INITIAL_LIVE_VALIDATION"
                )
                print(
                    "=" * 100
                )

                started = perf_counter()

                try:
                    run_live_validation(
                        provider=shared_provider,
                        volume_cache=volume_cache,
                        home_list=HOME_LIST,
                    )
                except Exception as error:
                    print(
                        "ERROR_TYPE:",
                        type(error).__name__,
                    )
                    print(
                        "ERROR:",
                        error,
                    )

                elapsed = (
                    perf_counter()
                    - started
                )

                print(
                    f"JOB_SECONDS: "
                    f"{elapsed:.2f}"
                )

                executed.add(
                    job_key
                )

            elif (
                clock == "16:30"
                and job_key not in executed
            ):
                print()
                print(
                    "=" * 100
                )
                print(
                    f"[{current_stamp()}] "
                    "STARTING: "
                    "OPEN_MARKET_VALIDATION"
                )
                print(
                    "=" * 100
                )

                started = perf_counter()

                try:
                    run_live_validation(
                        provider=shared_provider,
                        volume_cache=volume_cache,
                        home_list=HOME_LIST,
                    )
                except Exception as error:
                    print(
                        "ERROR_TYPE:",
                        type(error).__name__,
                    )
                    print(
                        "ERROR:",
                        error,
                    )

                elapsed = (
                    perf_counter()
                    - started
                )

                print(
                    f"JOB_SECONDS: "
                    f"{elapsed:.2f}"
                )

                executed.add(
                    job_key
                )

            elif (
                clock == "16:45"
                and job_key not in executed
            ):
                print()
                print(
                    "=" * 100
                )
                print(
                    f"[{current_stamp()}] "
                    "STARTING: "
                    "TOP_3_SHADOW_VALIDATION"
                )
                print(
                    "=" * 100
                )

                started = perf_counter()

                try:
                    run_shadow_decision(
                        send_email=False,
                        provider=shared_provider,
                        volume_cache=volume_cache,
                        home_list=HOME_LIST,
                    )
                except Exception as error:
                    print(
                        "ERROR_TYPE:",
                        type(error).__name__,
                    )
                    print(
                        "ERROR:",
                        error,
                    )

                elapsed = (
                    perf_counter()
                    - started
                )

                print(
                    f"JOB_SECONDS: "
                    f"{elapsed:.2f}"
                )

                executed.add(
                    job_key
                )

            elif (
                clock == "17:00"
                and job_key not in executed
            ):
                print()
                print(
                    "=" * 100
                )
                print(
                    f"[{current_stamp()}] "
                    "STARTING: "
                    "FINAL_SHADOW_DECISION"
                )
                print(
                    "=" * 100
                )

                started = perf_counter()

                try:
                    final_snapshot = (
                        run_shadow_decision(
                            send_email=True,
                            provider=shared_provider,
                            volume_cache=volume_cache,
                            home_list=HOME_LIST,
                        )
                    )
                except Exception as error:
                    print(
                        "ERROR_TYPE:",
                        type(error).__name__,
                    )
                    print(
                        "ERROR:",
                        error,
                    )

                elapsed = (
                    perf_counter()
                    - started
                )

                print(
                    f"JOB_SECONDS: "
                    f"{elapsed:.2f}"
                )

                executed.add(
                    job_key
                )

            elif (
                clock in {
                    "17:15",
                    "17:30",
                }
                and job_key not in executed
            ):
                print()
                print(
                    "=" * 100
                )
                print(
                    f"[{current_stamp()}] "
                    "STARTING: "
                    "17:00 TICKER REVALIDATION"
                )
                print(
                    "=" * 100
                )

                try:
                    run_shadow_revalidation(
                        final_snapshot
                    )
                except Exception as error:
                    print(
                        "ERROR_TYPE:",
                        type(error).__name__,
                    )
                    print(
                        "ERROR:",
                        error,
                    )

                executed.add(
                    job_key
                )

            if clock > "17:30":
                print()
                print(
                    f"[{current_stamp()}] "
                    "TODAY'S SHADOW WINDOW "
                    "COMPLETED"
                )
                return 0

            time.sleep(
                5
            )

    except KeyboardInterrupt:
        print()
        print(
            f"[{current_stamp()}] "
            "SYSTEM STOPPED MANUALLY"
        )
        return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
    