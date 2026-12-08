"""Fixed-seed randomised oracle tests.

Each test generates random inputs with a fixed seed and compares the
library implementation against an independent brute-force reference
written here in the test. Deterministic seeds keep failures reproducible.
"""

import random
import unittest
from datetime import datetime, timedelta

from social_post_scheduler import (
    PLATFORM_RULES,
    EngagementRecord,
    Post,
    PostQueue,
    PostStatus,
    detect_conflicts,
    make_variant,
    summarize_by_platform,
    summarize_by_timeslot,
    timeslot_of,
)

SEED = 20261209
BASE = datetime(2026, 12, 7, 0, 0)
PLATFORMS = ["x", "instagram", "tiktok", "linkedin", "youtube"]


def brute_force_conflicts(posts, min_interval_minutes):
    """Naive all-pairs reference for conflict detection."""
    found = set()
    timed = [
        p for p in posts
        if p.scheduled_at is not None and p.status is not PostStatus.DRAFT
    ]
    for i in range(len(timed)):
        for j in range(i + 1, len(timed)):
            a, b = timed[i], timed[j]
            if a.platform != b.platform:
                continue
            gap = abs((a.scheduled_at - b.scheduled_at).total_seconds()) / 60.0
            if gap < min_interval_minutes:
                found.add((a.platform, frozenset({a.id, b.id}), gap))
    return found


class TestRandomOracles(unittest.TestCase):
    def test_conflicts_match_brute_force(self):
        rng = random.Random(SEED)
        for trial in range(30):
            posts = []
            for index in range(rng.randint(0, 25)):
                posts.append(
                    Post(
                        platform=rng.choice(PLATFORMS),
                        content=f"post {index}",
                        scheduled_at=BASE + timedelta(
                            minutes=rng.randint(0, 2 * 24 * 60)
                        ),
                        status=rng.choice(
                            [PostStatus.SCHEDULED, PostStatus.PUBLISHED]
                        ),
                        id=f"t{trial}p{index}",
                    )
                )
            interval = rng.choice([15, 30, 60, 120, 240])
            expected = brute_force_conflicts(posts, interval)
            actual = {
                (c.platform, frozenset({c.first_id, c.second_id}), c.gap_minutes)
                for c in detect_conflicts(posts, interval)
            }
            self.assertEqual(actual, expected, f"trial {trial}")

    def test_queue_order_matches_sorted_reference(self):
        rng = random.Random(SEED + 1)
        queue = PostQueue()
        posts = []
        for index in range(60):
            if rng.random() < 0.25:
                post = queue.create(
                    rng.choice(PLATFORMS), f"draft {index}",
                    post_id=f"q{index}",
                )
            else:
                post = queue.create(
                    rng.choice(PLATFORMS), f"post {index}",
                    BASE + timedelta(minutes=rng.randint(0, 5000)),
                    PostStatus.SCHEDULED, post_id=f"q{index}",
                )
            posts.append(post)
        reference = sorted(
            posts,
            key=lambda p: (
                0 if p.scheduled_at is not None else 1,
                p.scheduled_at or p.created_at,
                p.created_at,
                p.id,
            ),
        )
        self.assertEqual(
            [p.id for p in queue.list_all()], [p.id for p in reference]
        )

    def test_analytics_match_brute_force_sums(self):
        rng = random.Random(SEED + 2)
        records = [
            EngagementRecord(
                post_id=f"r{index}",
                platform=rng.choice(PLATFORMS),
                published_at=BASE + timedelta(
                    hours=rng.randint(0, 24 * 6), minutes=rng.randint(0, 59)
                ),
                likes=rng.randint(0, 5000),
                comments=rng.randint(0, 400),
                shares=rng.randint(0, 300),
            )
            for index in range(120)
        ]
        by_platform = summarize_by_platform(records)
        for platform in PLATFORMS:
            subset = [r for r in records if r.platform == platform]
            if not subset:
                self.assertNotIn(platform, by_platform)
                continue
            stats = by_platform[platform]
            self.assertEqual(stats.posts, len(subset))
            self.assertEqual(stats.likes, sum(r.likes for r in subset))
            self.assertEqual(stats.comments, sum(r.comments for r in subset))
            self.assertEqual(stats.shares, sum(r.shares for r in subset))
            self.assertEqual(
                stats.weighted_score, sum(r.weighted_score for r in subset)
            )
        by_slot = summarize_by_timeslot(records)
        for slot in ("night", "morning", "afternoon", "evening"):
            subset = [
                r for r in records
                if timeslot_of(r.published_at.hour) == slot
            ]
            self.assertEqual(by_slot[slot].posts, len(subset))
            self.assertEqual(
                by_slot[slot].total, sum(r.total for r in subset)
            )

    def test_variants_always_fit_platform_rules(self):
        rng = random.Random(SEED + 3)
        words = ["launch", "creator", "week", "posts", "review", "growth"]
        for _ in range(80):
            content = " ".join(
                rng.choice(words) for _ in range(rng.randint(1, 400))
            )
            tags = [f"tag{i}" for i in range(rng.randint(0, 35))]
            link = "https://example.com/" + "x" * rng.randint(0, 60)
            for platform in PLATFORMS:
                variant = make_variant(content, platform, tags, link)
                rules = PLATFORM_RULES[platform]
                self.assertLessEqual(variant.char_count, rules.char_limit)
                self.assertLessEqual(len(variant.hashtags), rules.hashtag_limit)
                self.assertTrue(variant.valid, (platform, variant.issues))


if __name__ == "__main__":
    unittest.main()
