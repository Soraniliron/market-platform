from __future__ import annotations

from datetime import date

from decision.decision_engine import DecisionEngine
from scanner.live_context_builder import (
    LiveMarketContextBuilder,
)
from scanner.scanner_engine import MarketScanner
from scripts.live_shadow_decision import (
    ShadowDecisionSnapshot,
)


def run_shadow_revalidation(
    snapshot: ShadowDecisionSnapshot | None,
) -> None:
    print(
        "IDB PRIME - POST 17:00 SHADOW REVALIDATION"
    )
    print("=" * 100)

    if snapshot is None:
        print(
            "NO 17:00 SNAPSHOT AVAILABLE"
        )
        print(
            "NEW ENTRY SEARCH: DISABLED"
        )
        return

    ticker = snapshot.ticker
    trading_date = date.today()

    print(
        "ORIGINAL_TICKER:",
        ticker,
    )
    print(
        "ORIGINAL_DECISION:",
        snapshot.decision_status.value,
    )
    print(
        "ORIGINAL_SCORE:",
        snapshot.score,
    )

    builder = LiveMarketContextBuilder(
        lookback_days=10,
    )

    try:
        context = builder.build(
            ticker=ticker,
            timeframe_minutes=1,
            trading_date=trading_date,
        )

        scanner = MarketScanner(
            home_list=[ticker],
        )

        result = scanner.scan_ticker(
            ticker=ticker,
            timeframe_minutes=1,
            start_date=trading_date,
            end_date=trading_date,
            context=context,
        )

        decision = DecisionEngine().decide(
            scan_results=[result],
            limit=1,
        )

        print()
        print(
            "CURRENT_SCORE:",
            result.score,
        )
        print(
            "CURRENT_SCAN_STATUS:",
            result.status.value,
        )
        print(
            "CURRENT_DECISION_STATUS:",
            decision.decision_status.value,
        )
        print(
            "CURRENT_PRICE:",
            result.price,
        )
        print(
            "CURRENT_VWAP:",
            result.vwap,
        )
        print(
            "ABOVE_VWAP:",
            result.above_vwap,
        )

        print()
        print(
            "SAME_17_00_TICKER_ONLY: True"
        )
        print(
            "NEW ENTRY SEARCH: DISABLED"
        )
        print(
            "EMAIL: DISABLED"
        )
        print(
            "BROKER EXECUTION: DISABLED"
        )

    except ValueError as error:
        print(
            "REVALIDATION_BLOCKED:",
            str(error),
        )
        print(
            "NEW ENTRY SEARCH: DISABLED"
        )
        