import unittest
from datetime import datetime

from social_post_scheduler import Post, PostQueue, PostStatus


class TestPostModel(unittest.TestCase):
    def test_platform_alias_normalised(self):
        post = Post(platform="Twitter", content="hello", id="a1")
        self.assertEqual(post.platform, "x")

    def test_unknown_platform_rejected(self):
        with self.assertRaises(ValueError):
            Post(platform="myspace", content="hello")

    def test_empty_content_rejected(self):
        with self.assertRaises(ValueError):
            Post(platform="x", content="   ")

    def test_scheduled_requires_time(self):
        with self.assertRaises(ValueError):
            Post(platform="x", content="hi", status=PostStatus.SCHEDULED)

    def test_hashtags_cleaned_and_deduped(self):
        post = Post(
            platform="x", content="hi", hashtags=["#News", "news", " Tech "]
        )
        self.assertEqual(post.hashtags, ["News", "Tech"])

    def test_full_text(self):
        post = Post(
            platform="x",
            content="Launch day",
            hashtags=["ship"],
            link="https://example.com",
        )
        self.assertEqual(
            post.full_text(), "Launch day #ship https://example.com"
        )


class TestPostQueue(unittest.TestCase):
    def setUp(self):
        self.queue = PostQueue()
        self.queue.create(
            "x", "later", datetime(2026, 12, 7, 17, 0),
            PostStatus.SCHEDULED, post_id="p2",
        )
        self.queue.create(
            "instagram", "earlier", datetime(2026, 12, 7, 9, 0),
            PostStatus.SCHEDULED, post_id="p1",
        )
        self.queue.create("tiktok", "a draft", post_id="p3")

    def test_len_and_contains(self):
        self.assertEqual(len(self.queue), 3)
        self.assertIn("p1", self.queue)
        self.assertNotIn("nope", self.queue)

    def test_list_all_sorted_by_time_drafts_last(self):
        ids = [p.id for p in self.queue.list_all()]
        self.assertEqual(ids, ["p1", "p2", "p3"])

    def test_get_and_remove(self):
        self.assertEqual(self.queue.get("p1").content, "earlier")
        removed = self.queue.remove("p1")
        self.assertEqual(removed.id, "p1")
        self.assertEqual(len(self.queue), 2)
        with self.assertRaises(KeyError):
            self.queue.get("p1")
        with self.assertRaises(KeyError):
            self.queue.remove("p1")

    def test_duplicate_id_rejected(self):
        with self.assertRaises(ValueError):
            self.queue.create("x", "again", post_id="p1")

    def test_list_by_platform_and_status(self):
        self.assertEqual(
            [p.id for p in self.queue.list_by_platform("twitter")], ["p2"]
        )
        self.assertEqual(
            [p.id for p in self.queue.list_by_status(PostStatus.DRAFT)],
            ["p3"],
        )

    def test_update_status_and_reschedule(self):
        self.queue.reschedule("p3", datetime(2026, 12, 8, 10, 0))
        post = self.queue.get("p3")
        self.assertEqual(post.status, PostStatus.SCHEDULED)
        self.queue.update_status("p3", PostStatus.PUBLISHED)
        self.assertEqual(post.status, PostStatus.PUBLISHED)

    def test_update_status_requires_time(self):
        self.queue.create("x", "no time", post_id="p9")
        with self.assertRaises(ValueError):
            self.queue.update_status("p9", PostStatus.SCHEDULED)
        self.queue.update_status(
            "p9", PostStatus.SCHEDULED, datetime(2026, 12, 9, 9, 0)
        )
        self.assertEqual(self.queue.get("p9").status, PostStatus.SCHEDULED)

    def test_upcoming(self):
        upcoming = self.queue.upcoming(datetime(2026, 12, 7, 12, 0))
        self.assertEqual([p.id for p in upcoming], ["p2"])
        limited = self.queue.upcoming(datetime(2026, 12, 7, 0, 0), limit=1)
        self.assertEqual([p.id for p in limited], ["p1"])

    def test_counts_by_platform(self):
        self.assertEqual(
            self.queue.counts_by_platform(),
            {"x": 1, "instagram": 1, "tiktok": 1},
        )


if __name__ == "__main__":
    unittest.main()
