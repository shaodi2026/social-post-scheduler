"""Scheduling conflict detection.

Two posts on the same platform conflict when the gap between their
scheduled times is strictly smaller than the configured minimum interval.
Posts at the exact same moment therefore always conflict (gap 0).
Drafts are ignored by default because they have no committed slot.
"""

from __future__ import annotations

from .models import Conflict, Post, PostStatus

DEFAULT_MIN_INTERVAL_MINUTES = 60


def detect_conflicts(
    posts: list[Post],
    min_interval_minutes: float = DEFAULT_MIN_INTERVAL_MINUTES,
    include_drafts: bool = False,
) -> list[Conflict]:
    """Return every conflicting pair, sorted by platform then gap.

    Implementation: group by platform, sort each group by time, then scan
    forward with a sliding window while the gap stays below the minimum.
    This reports exactly the pairs a naive all-pairs scan would report.
    """
    if min_interval_minutes < 0:
        raise ValueError("min_interval_minutes must not be negative")

    by_platform: dict[str, list[Post]] = {}
    for post in posts:
        if post.scheduled_at is None:
            continue
        if not include_drafts and post.status is PostStatus.DRAFT:
            continue
        by_platform.setdefault(post.platform, []).append(post)

    conflicts: list[Conflict] = []
    for platform, group in by_platform.items():
        ordered = sorted(group, key=lambda p: (p.scheduled_at, p.id))
        for i, first in enumerate(ordered):
            for second in ordered[i + 1 :]:
                gap = (
                    second.scheduled_at - first.scheduled_at
                ).total_seconds() / 60.0
                if gap >= min_interval_minutes:
                    break
                reason = "same_time" if gap == 0 else "too_close"
                conflicts.append(
                    Conflict(
                        platform=platform,
                        first_id=first.id,
                        second_id=second.id,
                        gap_minutes=gap,
                        reason=reason,
                    )
                )

    conflicts.sort(
        key=lambda c: (c.platform, c.gap_minutes, c.first_id, c.second_id)
    )
    return conflicts


def has_conflict(
    posts: list[Post],
    min_interval_minutes: float = DEFAULT_MIN_INTERVAL_MINUTES,
    include_drafts: bool = False,
) -> bool:
    return bool(detect_conflicts(posts, min_interval_minutes, include_drafts))


def conflicts_for_post(
    post: Post,
    posts: list[Post],
    min_interval_minutes: float = DEFAULT_MIN_INTERVAL_MINUTES,
    include_drafts: bool = False,
) -> list[Conflict]:
    """Conflicts involving ``post`` against the rest of ``posts``."""
    others = [p for p in posts if p.id != post.id]
    return [
        c
        for c in detect_conflicts(
            [post, *others], min_interval_minutes, include_drafts
        )
        if post.id in (c.first_id, c.second_id)
    ]
