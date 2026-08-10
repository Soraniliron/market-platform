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


def main() -> int:
    trading_date = date.today()
    timeframe_minutes = 1

    builder = LiveMarketContextBuilder(
        lookback_days=10,
    )

    contexts = {}
    active_tickers = []

    for ticker in HOME_LIST:
        try:
            contexts[ticker] = builder.build(
                ticker=ticker,
                timeframe_minutes=timeframe_minutes,
                trading_date=trading_date,
            )

            active_tickers.append(
                ticker
            )

        except ValueError:
            continue

    if not active_tickers:
        print(
            "DUPLICATE CHECK: NO ACTIVE TICKERS"
        )
        return 1

    scanner = MarketScanner(
        home_list=active_tickers,
    )

    results = scanner.scan_home_list(
        timeframe_minutes=timeframe_minutes,
        start_date=trading_date,
        end_date=trading_date,
        contexts=contexts,
    )

    decision = DecisionEngine().decide(
        scan_results=results,
        limit=3,
    )

    signal = SignalBuilder().build(
        decision=decision,
        entry_context=None,
    )

    if signal is None:
        print(
            "DUPLICATE CHECK: NO SIGNAL"
        )
        return 1

    guard = DuplicateSignalGuard(
        cooldown_minutes=30,
    )

    first = guard.check(
        ticker=signal.ticker,
        status=signal.status.value,
        entry_price=signal.entry_price,
        stop_price=signal.stop_price,
        tp1_price=signal.tp1_price,
        tp2_price=signal.tp2_price,
    )

    second = guard.check(
        ticker=signal.ticker,
        status=signal.status.value,
        entry_price=signal.entry_price,
        stop_price=signal.stop_price,
        tp1_price=signal.tp1_price,
        tp2_price=signal.tp2_price,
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
        "FIRST_ALLOWED:",
        first.allowed,
    )
    print(
        "FIRST_REASON:",
        first.reason,
    )
    print(
        "SECOND_ALLOWED:",
        second.allowed,
    )
    print(
        "SECOND_REASON:",
        second.reason,
    )

    if (
        first.allowed is True
        and second.allowed is False
    ):
        print(
            "DUPLICATE GUARD LIVE CHECK: PASSED"
        )
        return 0

    print(
        "DUPLICATE GUARD LIVE CHECK: FAILED"
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
    