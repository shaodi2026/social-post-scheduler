"""Core data models for social-post-scheduler."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class PostStatus(str, Enum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    PUBLISHED = "published"


# Canonical platform keys. "twitter" is accepted as an alias for "x".
PLATFORMS = ("x", "instagram", "tiktok", "linkedin", "youtube")

_PLATFORM_ALIASES = {
    "twitter": "x",
    "x/twitter": "x",
    "ig": "instagram",
    "yt": "youtube",
}


def normalize_platform(platform: str) -> str:
    """Return the canonical platform key or raise ValueError."""
    key = platform.strip().lower()
    key = _PLATFORM_ALIASES.get(key, key)
    if key not in PLATFORMS:
        raise ValueError(
            f"unknown platform {platform!r}; expected one of {', '.join(PLATFORMS)}"
        )
    return key


@dataclass
class Post:
    """A single scheduled social-media post."""

    platform: str
    content: str
    scheduled_at: datetime | None = None
    status: PostStatus = PostStatus.DRAFT
    hashtags: list[str] = field(default_factory=list)
    link: str | None = None
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def __post_init__(self) -> None:
        self.platform = normalize_platform(self.platform)
        if isinstance(self.status, str):
            self.status = PostStatus(self.status.strip().lower())
        if not self.content or not self.content.strip():
            raise ValueError("post content must not be empty")
        self.content = self.content.strip()
        # Normalise hashtags: strip leading '#', drop empties, de-duplicate
        # while preserving order.
        seen: set[str] = set()
        cleaned: list[str] = []
        for tag in self.hashtags:
            value = tag.strip().lstrip("#")
            if value and value.lower() not in seen:
                seen.add(value.lower())
                cleaned.append(value)
        self.hashtags = cleaned
        if self.link is not None:
            self.link = self.link.strip() or None
        if self.status in (PostStatus.SCHEDULED, PostStatus.PUBLISHED):
            if self.scheduled_at is None:
                raise ValueError(
                    f"a {self.status.value} post requires scheduled_at"
                )

    def full_text(self) -> str:
        """Content plus hashtags and link, as a reader would see it."""
        parts = [self.content]
        if self.hashtags:
            parts.append(" ".join(f"#{tag}" for tag in self.hashtags))
        if self.link:
            parts.append(self.link)
        return " ".join(parts)


@dataclass(frozen=True)
class Conflict:
    """Two posts on one platform scheduled closer than the minimum gap."""

    platform: str
    first_id: str
    second_id: str
    gap_minutes: float
    reason: str  # "same_time" or "too_close"


@dataclass(frozen=True)
class EngagementRecord:
    """Observed engagement for one published post."""

    post_id: str
    platform: str
    published_at: datetime
    likes: int = 0
    comments: int = 0
    shares: int = 0

    def __post_init__(self) -> None:
        object.__setattr__(self, "platform", normalize_platform(self.platform))
        for name in ("likes", "comments", "shares"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name} must not be negative")

    @property
    def total(self) -> int:
        return self.likes + self.comments + self.shares

    @property
    def weighted_score(self) -> int:
        """Comments and shares signal deeper engagement than likes."""
        return self.likes + self.comments * 2 + self.shares * 3
