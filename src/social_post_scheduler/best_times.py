"""Best-posting-time suggestions from a built-in per-platform rules table.

The table encodes widely published creator guidance (local audience time):
short-form video peaks in the evening, professional networks peak on
weekday mornings and lunch breaks, and so on. It is a starting heuristic,
not a promise of reach; pair it with the analytics module to refine slots
from your own engagement history.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from .models import PLATFORMS, normalize_platform

# Weekday numbering follows date.weekday(): Monday=0 ... Sunday=6.
# Each platform maps a frozenset of weekdays to its suggested local times.
_RULES: dict[str, list[tuple[frozenset[int], tuple[time, ...]]]] = {
    "x": [
        (frozenset({0, 1, 2, 3, 4}), (time(9, 0), time(12, 0), time(17, 0))),
        (frozenset({5, 6}), (time(10, 0), time(14, 0))),
    ],
    "instagram": [
        (
            frozenset({0, 1, 2, 3, 4}),
            (time(11, 0), time(13, 0), time(19, 0)),
        ),
        (frozenset({5}), (time(10, 0), time(17, 0))),
        (frozenset({6}), (time(11, 0), time(18, 0))),
    ],
    "tiktok": [
        (
            frozenset({0, 1, 2, 3, 4}),
            (time(7, 0), time(12, 0), time(19, 0), time(21, 0)),
        ),
        (frozenset({5, 6}), (time(9, 0), time(13, 0), time(20, 0))),
    ],
    "linkedin": [
        (frozenset({1, 2, 3}), (time(8, 0), time(12, 0), time(17, 0))),
        (frozenset({0, 4}), (time(9, 0), time(12, 0))),
        (frozenset({5, 6}), (time(10, 0),)),
    ],
    "youtube": [
        (
            frozenset({0, 1, 2, 3, 4}),
            (time(14, 0), time(16, 0), time(20, 0)),
        ),
        (frozenset({5, 6}), (time(10, 0), time(14, 0), time(19, 0))),
    ],
}


def rules_table() -> dict[str, dict[str, list[str]]]:
    """Human-readable copy of the built-in rules, keyed by day group."""
    day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    table: dict[str, dict[str, list[str]]] = {}
    for platform in PLATFORMS:
        groups: dict[str, list[str]] = {}
        for days, slots in _RULES[platform]:
            label = ",".join(day_names[d] for d in sorted(days))
            groups[label] = [slot.strftime("%H:%M") for slot in slots]
        table[platform] = groups
    return table


def suggest_best_times(platform: str, on_date: date) -> list[datetime]:
    """Suggested posting datetimes for ``platform`` on ``on_date``."""
    key = normalize_platform(platform)
    weekday = on_date.weekday()
    for days, slots in _RULES[key]:
        if weekday in days:
            return [
                datetime.combine(on_date, slot) for slot in sorted(slots)
            ]
    return []


def suggest_for_all_platforms(on_date: date) -> dict[str, list[datetime]]:
    return {platform: suggest_best_times(platform, on_date) for platform in PLATFORMS}


def suggest_week(platform: str, week_start: date) -> dict[date, list[datetime]]:
    """Suggestions for the seven days starting at ``week_start``."""
    key = normalize_platform(platform)
    return {
        week_start + timedelta(days=offset): suggest_best_times(
            key, week_start + timedelta(days=offset)
        )
        for offset in range(7)
    }


def next_suggested_slot(platform: str, after: datetime) -> datetime:
    """First suggested slot strictly after ``after`` (searches 14 days)."""
    key = normalize_platform(platform)
    for offset in range(15):
        day = after.date() + timedelta(days=offset)
        for slot in suggest_best_times(key, day):
            if slot > after:
                return slot
    raise RuntimeError("no suggested slot found within 14 days")
