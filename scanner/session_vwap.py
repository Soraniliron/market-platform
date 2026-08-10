from __future__ import annotations

from datetime import datetime, time
from typing import Any
from zoneinfo import ZoneInfo


NEW_YORK = ZoneInfo(
    "America/New_York"
)

UTC = ZoneInfo(
    "UTC"
)

PREMARKET_SESSION_START = time(
    4,
    0,
)

REGULAR_SESSION_START = time(
    9,
    30,
)

REGULAR_SESSION_END = time(
    16,
    0,
)


def calculate_vwap_for_window(
    bars: list[dict[str, Any]],
    start_time: time,
    end_time: time,
) -> float:
    weighted_value = 0.0
    total_volume = 0.0

    for bar in bars:
        timestamp = bar.get("t")
        raw_vwap = bar.get("vw")
        raw_volume = bar.get("v")

        if (
            timestamp is None
            or raw_vwap is None
            or raw_volume is None
        ):
            continue

        bar_time = datetime.fromtimestamp(
            float(timestamp) / 1000.0,
            tz=UTC,
        ).astimezone(
            NEW_YORK
        ).time()

        if not (
            start_time
            <= bar_time
            < end_time
        ):
            continue

        vwap = float(
            raw_vwap
        )

        volume = float(
            raw_volume
        )

        if vwap <= 0:
            continue

        if volume <= 0:
            continue

        weighted_value += (
            vwap
            * volume
        )

        total_volume += volume

    if total_volume <= 0:
        raise ValueError(
            "No valid bars available "
            "for VWAP calculation"
        )

    return (
        weighted_value
        / total_volume
    )


def calculate_session_vwap(
    bars: list[dict[str, Any]],
) -> float:
    try:
        return calculate_vwap_for_window(
            bars=bars,
            start_time=REGULAR_SESSION_START,
            end_time=REGULAR_SESSION_END,
        )

    except ValueError as error:
        raise ValueError(
            "No valid regular-session bars "
            "available for VWAP calculation"
        ) from error


def calculate_premarket_vwap(
    bars: list[dict[str, Any]],
) -> float:
    try:
        return calculate_vwap_for_window(
            bars=bars,
            start_time=PREMARKET_SESSION_START,
            end_time=REGULAR_SESSION_START,
        )

    except ValueError as error:
        raise ValueError(
            "No valid premarket bars "
            "available for VWAP calculation"
        ) from error


def calculate_active_session_vwap(
    bars: list[dict[str, Any]],
) -> float:
    has_regular_session_bar = False

    for bar in bars:
        timestamp = bar.get("t")

        if timestamp is None:
            continue

        bar_time = datetime.fromtimestamp(
            float(timestamp) / 1000.0,
            tz=UTC,
        ).astimezone(
            NEW_YORK
        ).time()

        if (
            REGULAR_SESSION_START
            <= bar_time
            < REGULAR_SESSION_END
        ):
            has_regular_session_bar = True
            break

    if has_regular_session_bar:
        return calculate_session_vwap(
            bars
        )

    return calculate_premarket_vwap(
        bars
    )
    