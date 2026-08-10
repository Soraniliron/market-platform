from __future__ import annotations

from datetime import date

from config.home_list import HOME_LIST
from decision.decision_engine import DecisionEngine
from scanner.live_context_builder import (
    LiveMarketContextBuilder,
)
from scanner.scanner_engine import MarketScanner
from scheduler.signal_guard import (
    DuplicateSignalGuard,
)
from signals.signal_builder import SignalBuilder


def main() -> None:
    trading_date = date.today()
    timeframe_minutes = 1

    context_builder = LiveMarketContextBuilder(
        lookback_days=10,
    )

    scanner = MarketScanner(
        home_list=HOME_LIST,
    )

    decision_engine = DecisionEngine()
    signal_builder = SignalBuilder()

    guard = DuplicateSignalGuard(
        cooldown_minutes=30,
    )

    contexts = {}
    active_tickers = []
    blocked_tickers = []

    print(
        "IDB PRIME - LIVE SHADOW DECISION"
    )
    print(
        f"TRADING_DATE: {trading_date}"
    )
    print(
        f"HOME_LIST_COUNT: {len(HOME_LIST)}"
    )
    print("=" * 100)

    for ticker in HOME_LIST:
        try:
            context = context_builder.build(
                ticker=ticker,
                timeframe_minutes=(
                    timeframe_minutes
                ),
                trading_date=trading_date,
            )

            contexts[ticker] = context
            active_tickers.append(ticker)

        except ValueError as error:
            blocked_tickers.append(
                (
                    ticker,
                    str(error),
                )
            )

    if not active_tickers:
        print(
            "NO ACTIVE TICKERS"
        )
        print(
            "SHADOW DECISION: NO TRADE"
        )
        return

    scanner.home_list = active_tickers

    scan_results = scanner.scan_home_list(
        timeframe_minutes=(
            timeframe_minutes
        ),
        start_date=trading_date,
        end_date=trading_date,
        contexts=contexts,
    )

    decision = decision_engine.decide(
        scan_results=scan_results,
        limit=3,
    )

    signal = signal_builder.build(
        decision=decision,
        entry_context=None,
    )

    print()
    print(
        "================ RANKING ================"
    )

    for candidate in (
        decision.ranked_candidates
    ):
        print(
            f"#{candidate.rank} "
            f"{candidate.ticker} "
            f"score={candidate.score:.2f} "
            f"status={candidate.status.value}"
        )

    print()
    print(
        "================ DECISION ================"
    )
    print(
        "STATUS:",
        decision.decision_status.value,
    )
    print(
        "REASON:",
        decision.reason,
    )

    if signal is None:
        print(
            "SIGNAL: NONE"
        )
    else:
        guard_result = guard.check(
            ticker=signal.ticker,
            status=signal.status.value,
            entry_price=signal.entry_price,
            stop_price=signal.stop_price,
            tp1_price=signal.tp1_price,
            tp2_price=signal.tp2_price,
        )

        print()
        print(
            "================ SHADOW SIGNAL ================"
        )
        print(
            "TICKER:",
            signal.ticker,
        )
        print(
            "STATUS:",
            signal.status.value,
        )
        print(
            "SCORE:",
            signal.score,
        )
        print(
            "ENTRY:",
            signal.entry_price,
        )
        print(
            "STOP:",
            signal.stop_price,
        )
        print(
            "TP1:",
            signal.tp1_price,
        )
        print(
            "TP2:",
            signal.tp2_price,
        )
        print(
            "GUARD_ALLOWED:",
            guard_result.allowed,
        )
        print(
            "GUARD_REASON:",
            guard_result.reason,
        )

    print()
    print(
        "================ COVERAGE ================"
    )
    print(
        f"ACTIVE: {len(active_tickers)}"
    )
    print(
        f"BLOCKED: {len(blocked_tickers)}"
    )
    print(
        f"ACCOUNTED_FOR: "
        f"{len(active_tickers) + len(blocked_tickers)}"
        f"/{len(HOME_LIST)}"
    )

    print()
    print(
        "SIDE_EFFECTS:"
    )
    print(
        "EMAIL: DISABLED"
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
        "LIVE SHADOW DECISION: COMPLETED"
    )


if __name__ == "__main__":
    main()
    