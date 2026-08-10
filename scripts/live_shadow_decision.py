from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterable

from config.home_list import HOME_LIST
from config.settings import EMAIL_TO
from decision.decision_engine import DecisionEngine
from decision.models import DecisionStatus
from notifications.email_sender import EmailSender
from notifications.models import (
    EmailMessage,
    NotificationType,
)
from providers.market_provider import MarketProvider
from scanner.historical_volume_cache import (
    HistoricalVolumeBaselineCache,
)
from scanner.live_context_builder import (
    LiveMarketContextBuilder,
)
from scanner.scanner_engine import MarketScanner
from scheduler.signal_guard import (
    DuplicateSignalGuard,
)
from scripts.live_validation import (
    CachedMarketProvider,
)
from signals.signal_builder import SignalBuilder


@dataclass(frozen=True)
class ShadowDecisionSnapshot:
    trading_date: date
    ticker: str
    decision_status: DecisionStatus
    signal_status: DecisionStatus
    score: float
    reason: str
    active_count: int
    blocked_count: int


def _send_shadow_email(
    snapshot: ShadowDecisionSnapshot,
) -> None:
    subject = (
        "IDB PRIME | SHADOW FINAL DECISION | "
        f"{snapshot.ticker}"
    )

    body = (
        "IDB PRIME - SHADOW MODE\n\n"
        "THIS IS A SYSTEM VALIDATION MESSAGE.\n"
        "NO TRADE WAS EXECUTED.\n\n"
        f"Trading date: {snapshot.trading_date}\n"
        f"Ticker: {snapshot.ticker}\n"
        f"Decision: "
        f"{snapshot.decision_status.value.upper()}\n"
        f"Shadow signal: "
        f"{snapshot.signal_status.value.upper()}\n"
        f"Score: {snapshot.score:.2f}\n\n"
        "Entry: N/A - SHADOW MODE\n"
        "Stop: N/A - SHADOW MODE\n"
        "TP1: N/A - SHADOW MODE\n"
        "TP2: N/A - SHADOW MODE\n\n"
        f"Reason:\n{snapshot.reason}\n\n"
        "Coverage:\n"
        f"Active: {snapshot.active_count}\n"
        f"Blocked: {snapshot.blocked_count}\n"
        f"Accounted for: "
        f"{snapshot.active_count + snapshot.blocked_count}"
        f"/{snapshot.active_count + snapshot.blocked_count}\n"
    )

    message = EmailMessage(
        subject=subject,
        body_text=body,
        recipients=EMAIL_TO,
    )

    result = EmailSender().send(
        notification_type=(
            NotificationType.LEADING_CANDIDATE
        ),
        message=message,
    )

    print()
    print(
        "================ SHADOW EMAIL ================"
    )
    print(
        "STATUS:",
        result.status.value,
    )
    print(
        "SUBJECT:",
        result.subject,
    )
    print(
        "RECIPIENTS:",
        result.recipients,
    )
    print(
        "ATTEMPTS:",
        result.attempts_count,
    )

    if result.error_message:
        print(
            "ERROR:",
            result.error_message,
        )


def run_shadow_decision(
    *,
    send_email: bool = False,
    provider: MarketProvider | None = None,
    volume_cache: (
        HistoricalVolumeBaselineCache
        | None
    ) = None,
    home_list: Iterable[str] | None = None,
) -> ShadowDecisionSnapshot | None:
    trading_date = date.today()
    timeframe_minutes = 1

    tickers = list(
        HOME_LIST
        if home_list is None
        else home_list
    )

    base_provider = (
        provider
        or MarketProvider()
    )

    request_provider = CachedMarketProvider(
        provider=base_provider,
    )

    context_builder = LiveMarketContextBuilder(
        provider=request_provider,
        lookback_days=10,
        volume_cache=volume_cache,
    )

    scanner = MarketScanner(
        provider=request_provider,
        home_list=tickers,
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
        f"HOME_LIST_COUNT: {len(tickers)}"
    )
    print("=" * 100)

    for ticker in tickers:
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
        return None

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

    if (
        signal is None
        or decision.top_candidate is None
    ):
        print(
            "SIGNAL: NONE"
        )
        return None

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

    snapshot = ShadowDecisionSnapshot(
        trading_date=trading_date,
        ticker=decision.top_candidate.ticker,
        decision_status=(
            decision.decision_status
        ),
        signal_status=signal.status,
        score=decision.top_candidate.score,
        reason=decision.reason,
        active_count=len(active_tickers),
        blocked_count=len(blocked_tickers),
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
        f"/{len(tickers)}"
    )

    print()
    print(
        "SIDE_EFFECTS:"
    )
    print(
        "EMAIL:",
        (
            "SHADOW FINAL ONLY"
            if send_email
            else "DISABLED"
        ),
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

    if send_email:
        _send_shadow_email(
            snapshot
        )

    print()
    print(
        "LIVE SHADOW DECISION: COMPLETED"
    )

    return snapshot


def main() -> None:
    run_shadow_decision(
        send_email=False,
    )


if __name__ == "__main__":
    main()
    