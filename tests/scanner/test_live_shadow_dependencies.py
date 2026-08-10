from __future__ import annotations

from unittest.mock import Mock

from scanner.historical_volume_cache import (
    HistoricalVolumeBaselineCache,
)


def test_shadow_decision_accepts_shared_dependencies() -> None:
    from scripts.live_shadow_decision import (
        run_shadow_decision,
    )

    provider = Mock()

    volume_cache = Mock(
        spec=HistoricalVolumeBaselineCache
    )

    result = run_shadow_decision(
        send_email=False,
        provider=provider,
        volume_cache=volume_cache,
        home_list=[],
    )

    assert result is None


def test_shadow_decision_does_not_require_email_when_disabled() -> None:
    from scripts.live_shadow_decision import (
        run_shadow_decision,
    )

    provider = Mock()

    volume_cache = Mock(
        spec=HistoricalVolumeBaselineCache
    )

    result = run_shadow_decision(
        send_email=False,
        provider=provider,
        volume_cache=volume_cache,
        home_list=[],
    )

    assert result is None
    