"""Per-platform post variants: truncation, hashtags, links, validation."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .models import PLATFORMS, normalize_platform

ELLIPSIS = "…"


@dataclass(frozen=True)
class PlatformRules:
    char_limit: int
    hashtag_limit: int
    link_char_cost: int | None  # None means the link counts at full length
    links_clickable: bool


PLATFORM_RULES: dict[str, PlatformRules] = {
    # X wraps every link to a fixed 23 characters (t.co).
    "x": PlatformRules(
        char_limit=280, hashtag_limit=3, link_char_cost=23, links_clickable=True
    ),
    # Instagram captions cannot carry clickable links; point to the bio.
    "instagram": PlatformRules(
        char_limit=2200, hashtag_limit=30, link_char_cost=None,
        links_clickable=False,
    ),
    "tiktok": PlatformRules(
        char_limit=2200, hashtag_limit=20, link_char_cost=None,
        links_clickable=False,
    ),
    "linkedin": PlatformRules(
        char_limit=3000, hashtag_limit=5, link_char_cost=None,
        links_clickable=True,
    ),
    "youtube": PlatformRules(
        char_limit=5000, hashtag_limit=15, link_char_cost=None,
        links_clickable=True,
    ),
}

_URL_RE = re.compile(r"https?://\S+")
_HASHTAG_RE = re.compile(r"#(\w+)")


def effective_length(text: str, platform: str) -> int:
    """Length as the platform counts it (X links cost a flat 23)."""
    rules = PLATFORM_RULES[normalize_platform(platform)]
    if rules.link_char_cost is None:
        return len(text)
    length = len(text)
    for match in _URL_RE.finditer(text):
        length += rules.link_char_cost - len(match.group(0))
    return length


def count_hashtags(text: str) -> int:
    return len(_HASHTAG_RE.findall(text))


@dataclass
class Variant:
    platform: str
    text: str
    hashtags: list[str]
    link: str | None
    truncated: bool
    issues: list[str] = field(default_factory=list)

    @property
    def char_count(self) -> int:
        return effective_length(self.text, self.platform)

    @property
    def valid(self) -> bool:
        return not self.issues


def validate_text(text: str, platform: str) -> list[str]:
    """Return rule violations for ``text`` on ``platform`` (empty = valid)."""
    key = normalize_platform(platform)
    rules = PLATFORM_RULES[key]
    issues: list[str] = []
    length = effective_length(text, key)
    if length > rules.char_limit:
        issues.append(
            f"too long for {key}: {length} chars exceeds limit "
            f"{rules.char_limit}"
        )
    tags = count_hashtags(text)
    if tags > rules.hashtag_limit:
        issues.append(
            f"too many hashtags for {key}: {tags} exceeds limit "
            f"{rules.hashtag_limit}"
        )
    if not rules.links_clickable and _URL_RE.search(text):
        if "link in bio" not in text.lower():
            issues.append(
                f"{key} captions do not support clickable links; "
                "use a 'link in bio' call to action instead"
            )
    if not text.strip():
        issues.append("text must not be empty")
    return issues


def _truncate_to_fit(body: str, suffix: str, platform: str) -> tuple[str, bool]:
    """Shorten ``body`` so body + suffix fits the platform limit."""
    rules = PLATFORM_RULES[platform]
    full = f"{body}{suffix}" if suffix else body
    if effective_length(full, platform) <= rules.char_limit:
        return full, False
    # Reserve room for the suffix and the ellipsis, then cut the body.
    suffix_cost = effective_length(suffix, platform) if suffix else 0
    budget = rules.char_limit - suffix_cost - len(ELLIPSIS)
    if budget < 1:
        # Suffix alone overflows; drop the body entirely.
        return f"{ELLIPSIS}{suffix}"[: rules.char_limit], True
    cut = body[:budget].rstrip()
    # Prefer cutting at a word boundary when one is nearby.
    space = cut.rfind(" ")
    if space > budget * 0.6:
        cut = cut[:space].rstrip()
    cut = cut.rstrip(",;:").rstrip()
    return f"{cut}{ELLIPSIS}{suffix}", True


def make_variant(
    content: str,
    platform: str,
    hashtags: list[str] | None = None,
    link: str | None = None,
) -> Variant:
    """Build one platform-ready variant of a base post.

    Hashtags are capped at the platform limit (first ones win). On
    platforms without clickable caption links the raw URL is replaced by
    a "link in bio" call to action. Overlong bodies are truncated with
    an ellipsis so the result always fits the character limit.
    """
    key = normalize_platform(platform)
    rules = PLATFORM_RULES[key]
    if not content or not content.strip():
        raise ValueError("content must not be empty")
    body = content.strip()

    tags: list[str] = []
    seen: set[str] = set()
    for tag in hashtags or []:
        value = tag.strip().lstrip("#")
        if value and value.lower() not in seen:
            seen.add(value.lower())
            tags.append(value)
    tags = tags[: rules.hashtag_limit]

    suffix_parts: list[str] = []
    if tags:
        suffix_parts.append(" ".join(f"#{tag}" for tag in tags))
    effective_link = link.strip() if link else None
    if effective_link:
        if rules.links_clickable:
            suffix_parts.append(effective_link)
        else:
            suffix_parts.append("Link in bio")
    suffix = (" " + " ".join(suffix_parts)) if suffix_parts else ""

    text, truncated = _truncate_to_fit(body, suffix, key)
    variant = Variant(
        platform=key,
        text=text,
        hashtags=tags,
        link=effective_link if rules.links_clickable else None,
        truncated=truncated,
    )
    variant.issues = validate_text(text, key)
    return variant


def make_variants(
    content: str,
    platforms: list[str] | None = None,
    hashtags: list[str] | None = None,
    link: str | None = None,
) -> dict[str, Variant]:
    """Variants for every requested platform (default: all five)."""
    targets = platforms if platforms is not None else list(PLATFORMS)
    return {
        normalize_platform(p): make_variant(content, p, hashtags, link)
        for p in targets
    }
