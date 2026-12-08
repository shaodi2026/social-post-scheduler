"""social-post-scheduler: plan, check, export and review social posts."""

from .analytics import (
    BucketStats,
    ReviewReport,
    format_review_report,
    generate_review_report,
    summarize_by_hour,
    summarize_by_platform,
    summarize_by_timeslot,
    timeslot_of,
)
from .best_times import (
    next_suggested_slot,
    rules_table,
    suggest_best_times,
    suggest_for_all_platforms,
    suggest_week,
)
from .conflicts import conflicts_for_post, detect_conflicts, has_conflict
from .exporters import export_csv, export_markdown_week
from .models import (
    PLATFORMS,
    Conflict,
    EngagementRecord,
    Post,
    PostStatus,
    normalize_platform,
)
from .queue import PostQueue
from .variants import (
    PLATFORM_RULES,
    PlatformRules,
    Variant,
    count_hashtags,
    effective_length,
    make_variant,
    make_variants,
    validate_text,
)

__version__ = "1.0.0"

__all__ = [
    "PLATFORMS",
    "PLATFORM_RULES",
    "BucketStats",
    "Conflict",
    "EngagementRecord",
    "PlatformRules",
    "Post",
    "PostQueue",
    "PostStatus",
    "ReviewReport",
    "Variant",
    "__version__",
    "conflicts_for_post",
    "count_hashtags",
    "detect_conflicts",
    "effective_length",
    "export_csv",
    "export_markdown_week",
    "format_review_report",
    "generate_review_report",
    "has_conflict",
    "make_variant",
    "make_variants",
    "next_suggested_slot",
    "normalize_platform",
    "rules_table",
    "suggest_best_times",
    "suggest_for_all_platforms",
    "suggest_week",
    "summarize_by_hour",
    "summarize_by_platform",
    "summarize_by_timeslot",
    "timeslot_of",
    "validate_text",
]
