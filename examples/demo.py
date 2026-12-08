"""End-to-end demo: queue, conflicts, best times, variants, export, review.

Run from the repository root:

    PYTHONPATH=src python3 examples/demo.py
"""

from datetime import date, datetime

from social_post_scheduler import (
    EngagementRecord,
    PostQueue,
    PostStatus,
    detect_conflicts,
    export_csv,
    export_markdown_week,
    format_review_report,
    generate_review_report,
    make_variants,
    suggest_best_times,
)

MONDAY = date(2026, 12, 7)  # a Monday


def main() -> None:
    queue = PostQueue()
    queue.create(
        "x",
        "We shipped a tiny tool that plans a week of posts in minutes.",
        scheduled_at=datetime(2026, 12, 7, 9, 0),
        status=PostStatus.SCHEDULED,
        hashtags=["buildinpublic", "creators"],
        post_id="p1",
    )
    queue.create(
        "x",
        "Second post squeezed too close to the first one.",
        scheduled_at=datetime(2026, 12, 7, 9, 30),
        status=PostStatus.SCHEDULED,
        post_id="p2",
    )
    queue.create(
        "instagram",
        "Behind the scenes: our content calendar wall.",
        scheduled_at=datetime(2026, 12, 7, 19, 0),
        status=PostStatus.SCHEDULED,
        hashtags=["contentcreator", "bts"],
        post_id="p3",
    )
    queue.create(
        "tiktok",
        "60-second tour of the new studio setup.",
        scheduled_at=datetime(2026, 12, 8, 21, 0),
        status=PostStatus.SCHEDULED,
        hashtags=["studiotour"],
        post_id="p4",
    )
    queue.create(
        "linkedin",
        "Draft: quarterly lessons from running a content factory.",
        post_id="p5",
    )

    print("=== Queue (time order) ===")
    for post in queue.list_all():
        stamp = (
            post.scheduled_at.strftime("%Y-%m-%d %H:%M")
            if post.scheduled_at
            else "unscheduled"
        )
        print(f"{post.id} [{post.platform}] {stamp} ({post.status.value})")

    print()
    print("=== Conflicts (min interval 60 minutes) ===")
    conflicts = detect_conflicts(queue.list_all(), min_interval_minutes=60)
    for conflict in conflicts:
        print(
            f"{conflict.platform}: {conflict.first_id} vs "
            f"{conflict.second_id}, gap {conflict.gap_minutes:.0f} min "
            f"({conflict.reason})"
        )

    print()
    print("=== Best times ===")
    for platform in ("x", "tiktok", "linkedin"):
        slots = suggest_best_times(platform, MONDAY)
        rendered = ", ".join(slot.strftime("%H:%M") for slot in slots)
        print(f"{platform} on {MONDAY.isoformat()}: {rendered}")

    print()
    print("=== Variants ===")
    long_copy = (
        "We rebuilt our whole content pipeline this week: one brief in, "
        "a week of platform-ready posts out, with conflict checks, "
        "best-time slots and an engagement review at the end. "
        "Here is exactly how the workflow runs, step by step, "
        "including the mistakes we made on the first attempt."
    )
    variants = make_variants(
        long_copy,
        hashtags=["contentops", "creators", "buildinpublic", "marketing"],
        link="https://example.com/pipeline",
    )
    for platform in ("x", "instagram", "linkedin"):
        variant = variants[platform]
        print(
            f"[{platform}] {variant.char_count} chars, "
            f"truncated={variant.truncated}, valid={variant.valid}"
        )
        print(variant.text)

    print()
    print("=== CSV calendar ===")
    print(export_csv(queue.list_all()), end="")

    print()
    print("=== Markdown week ===")
    print(export_markdown_week(queue.list_all(), MONDAY), end="")

    print()
    print("=== Engagement review ===")
    records = [
        EngagementRecord("p1", "x", datetime(2026, 12, 7, 9, 0), 120, 18, 9),
        EngagementRecord("p3", "instagram", datetime(2026, 12, 7, 19, 0), 340, 42, 15),
        EngagementRecord("p4", "tiktok", datetime(2026, 12, 8, 21, 0), 980, 96, 120),
        EngagementRecord("p6", "x", datetime(2026, 12, 8, 12, 0), 80, 6, 3),
        EngagementRecord("p7", "tiktok", datetime(2026, 12, 9, 12, 0), 210, 20, 18),
        EngagementRecord("p8", "linkedin", datetime(2026, 12, 9, 8, 0), 45, 11, 4),
    ]
    report = generate_review_report(records)
    print(format_review_report(report), end="")


if __name__ == "__main__":
    main()
