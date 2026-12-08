import unittest
from datetime import datetime, timedelta

from social_post_scheduler import Post, PostStatus, detect_conflicts, has_conflict
from social_post_scheduler.conflicts import conflicts_for_post

BASE = datetime(2026, 12, 7, 9, 0)


def make(post_id, platform, minutes, status=PostStatus.SCHEDULED):
    return Post(
        platform=platform,
        content=f"post {post_id}",
        scheduled_at=BASE + timedelta(minutes=minutes),
        status=status,
        id=post_id,
    )


class TestConflicts(unittest.TestCase):
    def test_too_close_same_platform(self):
        posts = [make("a", "x", 0), make("b", "x", 30)]
        conflicts = detect_conflicts(posts, min_interval_minutes=60)
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0].reason, "too_close")
        self.assertEqual(conflicts[0].gap_minutes, 30.0)

    def test_same_moment_is_conflict(self):
        posts = [make("a", "x", 0), make("b", "x", 0)]
        conflicts = detect_conflicts(posts, min_interval_minutes=60)
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0].reason, "same_time")
        self.assertEqual(conflicts[0].gap_minutes, 0.0)

    def test_exactly_min_interval_is_fine(self):
        posts = [make("a", "x", 0), make("b", "x", 60)]
        self.assertEqual(detect_conflicts(posts, 60), [])
        self.assertFalse(has_conflict(posts, 60))

    def test_different_platforms_do_not_conflict(self):
        posts = [make("a", "x", 0), make("b", "instagram", 5)]
        self.assertEqual(detect_conflicts(posts, 60), [])

    def test_drafts_ignored_by_default(self):
        posts = [
            make("a", "x", 0),
            make("b", "x", 10, status=PostStatus.DRAFT),
        ]
        # Drafts need a time to participate; give it one via SCHEDULED path.
        posts[1].status = PostStatus.DRAFT
        self.assertEqual(detect_conflicts(posts, 60), [])
        self.assertEqual(len(detect_conflicts(posts, 60, include_drafts=True)), 1)

    def test_configurable_interval(self):
        posts = [make("a", "x", 0), make("b", "x", 45)]
        self.assertEqual(len(detect_conflicts(posts, 60)), 1)
        self.assertEqual(detect_conflicts(posts, 30), [])

    def test_chain_reports_all_pairs_within_window(self):
        posts = [make("a", "x", 0), make("b", "x", 20), make("c", "x", 40)]
        conflicts = detect_conflicts(posts, 60)
        pairs = {(c.first_id, c.second_id) for c in conflicts}
        self.assertEqual(pairs, {("a", "b"), ("a", "c"), ("b", "c")})

    def test_negative_interval_rejected(self):
        with self.assertRaises(ValueError):
            detect_conflicts([], -1)

    def test_conflicts_for_post(self):
        posts = [make("a", "x", 0), make("b", "x", 30), make("c", "x", 300)]
        mine = conflicts_for_post(posts[0], posts, 60)
        self.assertEqual(len(mine), 1)
        self.assertEqual(mine[0].second_id, "b")
        self.assertEqual(conflicts_for_post(posts[2], posts, 60), [])


if __name__ == "__main__":
    unittest.main()
