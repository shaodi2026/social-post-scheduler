"""Engagement aggregation and post-campaign review reports."""

from __future__ import annotations

from dataclasses import dataclass

from .models import EngagementRecord

# Time-of-day buckets used for slot analysis (local hour of publication).
TIMESLOTS = ("night", "morning", "afternoon", "evening")


def timeslot_of(hour: int) -> str:
    if not 0 <= hour <= 23:
        raise ValueError("hour must be between 0 and 23")
    if hour < 6:
        return "night"
    if hour < 12:
        return "morning"
    if hour < 18:
        return "afternoon"
    return "evening"


@dataclass
class BucketStats:
    posts: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    weighted_score: int = 0

    @property
    def total(self) -> int:
        return self.likes + self.comments + self.shares

    @property
    def avg_weighted(self) -> float:
        return self.weighted_score / self.posts if self.posts else 0.0

    def add(self, record: EngagementRecord) -> None:
        self.posts += 1
        self.likes += record.likes
        self.comments += record.comments
        self.shares += record.shares
        self.weighted_score += record.weighted_score


def summarize_by_platform(
    records: list[EngagementRecord],
) -> dict[str, BucketStats]:
    summary: dict[str, BucketStats] = {}
    for record in records:
        summary.setdefault(record.platform, BucketStats()).add(record)
    return summary


def summarize_by_timeslot(
    records: list[EngagementRecord],
) -> dict[str, BucketStats]:
    summary: dict[str, BucketStats] = {slot: BucketStats() for slot in TIMESLOTS}
    for record in records:
        summary[timeslot_of(record.published_at.hour)].add(record)
    return summary


def summarize_by_hour(
    records: list[EngagementRecord],
) -> dict[int, BucketStats]:
    summary: dict[int, BucketStats] = {}
    for record in records:
        summary.setdefault(record.published_at.hour, BucketStats()).add(record)
    return summary


@dataclass
class ReviewReport:
    total_posts: int
    total_engagement: int
    best_platform: str | None
    best_timeslot: str | None
    best_hour: int | None
    by_platform: dict[str, BucketStats]
    by_timeslot: dict[str, BucketStats]
    suggestions: list[str]


def _best_key(stats: dict) -> object | None:
    """Key with the highest average weighted score (ties: more posts)."""
    candidates = [(key, s) for key, s in stats.items() if s.posts > 0]
    if not candidates:
        return None
    return max(candidates, key=lambda item: (item[1].avg_weighted, item[1].posts))[0]


def generate_review_report(records: list[EngagementRecord]) -> ReviewReport:
    """Aggregate engagement and derive best platform/slot plus suggestions.

    Rankings use average weighted score per post (likes + 2*comments +
    3*shares) so a platform with more posts does not win by volume alone.
    """
    by_platform = summarize_by_platform(records)
    by_timeslot = summarize_by_timeslot(records)
    by_hour = summarize_by_hour(records)

    best_platform = _best_key(by_platform)
    best_timeslot = _best_key(by_timeslot)
    best_hour = _best_key(by_hour)

    suggestions: list[str] = []
    if not records:
        suggestions.append(
            "No engagement data yet: publish on the suggested slots for "
            "two weeks, then re-run this review."
        )
    else:
        if best_platform is not None:
            stats = by_platform[best_platform]
            suggestions.append(
                f"Double down on {best_platform}: it averages "
                f"{stats.avg_weighted:.1f} weighted engagement per post "
                f"across {stats.posts} posts."
            )
        if best_timeslot is not None:
            suggestions.append(
                f"Shift more posts into the {best_timeslot} slot, "
                "currently the strongest time band."
            )
        if best_hour is not None:
            suggestions.append(
                f"Anchor flagship posts near {best_hour:02d}:00, the "
                "best-performing publication hour."
            )
        weakest = [
            (platform, s) for platform, s in by_platform.items() if s.posts >= 3
        ]
        if len(weakest) >= 2:
            low_platform, low_stats = min(
                weakest, key=lambda item: item[1].avg_weighted
            )
            if low_platform != best_platform:
                suggestions.append(
                    f"Review {low_platform} creative or cadence: it "
                    f"averages only {low_stats.avg_weighted:.1f} weighted "
                    "engagement per post."
                )
        total_comments = sum(r.comments for r in records)
        total_shares = sum(r.shares for r in records)
        if total_shares == 0:
            suggestions.append(
                "No shares recorded: add save/share prompts and "
                "quotable hooks to lift distribution."
            )
        elif total_comments == 0:
            suggestions.append(
                "No comments recorded: end posts with a direct "
                "question to invite replies."
            )

    return ReviewReport(
        total_posts=len(records),
        total_engagement=sum(r.total for r in records),
        best_platform=best_platform,  # type: ignore[arg-type]
        best_timeslot=best_timeslot,  # type: ignore[arg-type]
        best_hour=best_hour,  # type: ignore[arg-type]
        by_platform=by_platform,
        by_timeslot=by_timeslot,
        suggestions=suggestions,
    )


def format_review_report(report: ReviewReport) -> str:
    lines = [
        "# Engagement review",
        "",
        f"Posts analysed: {report.total_posts}",
        f"Total engagement: {report.total_engagement}",
        f"Best platform: {report.best_platform or 'n/a'}",
        f"Best time slot: {report.best_timeslot or 'n/a'}",
        "Best hour: "
        + (f"{report.best_hour:02d}:00" if report.best_hour is not None else "n/a"),
        "",
        "## By platform",
        "",
        "| Platform | Posts | Likes | Comments | Shares | Avg weighted |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for platform in sorted(report.by_platform):
        s = report.by_platform[platform]
        lines.append(
            f"| {platform} | {s.posts} | {s.likes} | {s.comments} | "
            f"{s.shares} | {s.avg_weighted:.1f} |"
        )
    lines += [
        "",
        "## By time slot",
        "",
        "| Slot | Posts | Likes | Comments | Shares | Avg weighted |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for slot in TIMESLOTS:
        s = report.by_timeslot[slot]
        lines.append(
            f"| {slot} | {s.posts} | {s.likes} | {s.comments} | "
            f"{s.shares} | {s.avg_weighted:.1f} |"
        )
    lines += ["", "## Suggestions", ""]
    for suggestion in report.suggestions:
        lines.append(f"- {suggestion}")
    return "\n".join(lines) + "\n"
