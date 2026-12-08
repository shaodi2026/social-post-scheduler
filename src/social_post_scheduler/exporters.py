"""Publishing-calendar export to CSV and Markdown weekly views."""

from __future__ import annotations

import csv
import io
from datetime import date, timedelta

from .models import Post

_CSV_HEADER = [
    "id",
    "platform",
    "scheduled_at",
    "status",
    "content",
    "hashtags",
    "link",
]


def _sorted_posts(posts: list[Post]) -> list[Post]:
    return sorted(
        posts,
        key=lambda p: (
            p.scheduled_at is None,
            p.scheduled_at,
            p.platform,
            p.id,
        ),
    )


def export_csv(posts: list[Post]) -> str:
    """CSV calendar, one row per post, earliest first."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(_CSV_HEADER)
    for post in _sorted_posts(posts):
        writer.writerow(
            [
                post.id,
                post.platform,
                post.scheduled_at.isoformat() if post.scheduled_at else "",
                post.status.value,
                post.content,
                " ".join(f"#{tag}" for tag in post.hashtags),
                post.link or "",
            ]
        )
    return buffer.getvalue()


def _snippet(text: str, limit: int = 40) -> str:
    text = text.replace("|", "\\|").replace("\n", " ")
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def export_markdown_week(posts: list[Post], week_start: date) -> str:
    """Markdown weekly calendar for the 7 days from ``week_start``.

    Each day gets its own section listing that day's posts in time order.
    Drafts without a scheduled time are listed in a trailing section so
    nothing silently disappears from the plan.
    """
    days = [week_start + timedelta(days=offset) for offset in range(7)]
    by_day: dict[date, list[Post]] = {day: [] for day in days}
    unscheduled: list[Post] = []
    for post in posts:
        if post.scheduled_at is None:
            unscheduled.append(post)
        elif post.scheduled_at.date() in by_day:
            by_day[post.scheduled_at.date()].append(post)

    lines = [
        f"# Publishing calendar: {days[0].isoformat()} to "
        f"{days[-1].isoformat()}",
        "",
    ]
    for day in days:
        lines.append(f"## {day.strftime('%A')} {day.isoformat()}")
        lines.append("")
        day_posts = sorted(
            by_day[day], key=lambda p: (p.scheduled_at, p.platform, p.id)
        )
        if not day_posts:
            lines.append("- No posts scheduled.")
        for post in day_posts:
            stamp = post.scheduled_at.strftime("%H:%M")
            lines.append(
                f"- {stamp} [{post.platform}] ({post.status.value}) "
                f"{_snippet(post.content)}"
            )
        lines.append("")
    if unscheduled:
        lines.append("## Unscheduled drafts")
        lines.append("")
        for post in sorted(unscheduled, key=lambda p: (p.platform, p.id)):
            lines.append(
                f"- [{post.platform}] ({post.status.value}) "
                f"{_snippet(post.content)}"
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
