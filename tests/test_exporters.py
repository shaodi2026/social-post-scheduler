import csv
import io
import unittest
from datetime import date, datetime

from social_post_scheduler import Post, PostStatus, export_csv, export_markdown_week

MONDAY = date(2026, 12, 7)


def sample_posts():
    return [
        Post(
            platform="x",
            content="Morning launch, with comma",
            scheduled_at=datetime(2026, 12, 7, 9, 0),
            status=PostStatus.SCHEDULED,
            hashtags=["ship"],
            link="https://example.com",
            id="p1",
        ),
        Post(
            platform="tiktok",
            content="Evening tour",
            scheduled_at=datetime(2026, 12, 8, 21, 0),
            status=PostStatus.SCHEDULED,
            id="p2",
        ),
        Post(platform="linkedin", content="Untimed draft", id="p3"),
    ]


class TestExporters(unittest.TestCase):
    def test_csv_header_and_rows(self):
        text = export_csv(sample_posts())
        rows = list(csv.reader(io.StringIO(text)))
        self.assertEqual(
            rows[0],
            ["id", "platform", "scheduled_at", "status", "content",
             "hashtags", "link"],
        )
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[1][0], "p1")
        self.assertEqual(rows[1][4], "Morning launch, with comma")
        self.assertEqual(rows[1][5], "#ship")
        self.assertEqual(rows[3][0], "p3")
        self.assertEqual(rows[3][2], "")

    def test_csv_empty_queue_is_header_only(self):
        rows = list(csv.reader(io.StringIO(export_csv([]))))
        self.assertEqual(len(rows), 1)

    def test_markdown_week_structure(self):
        text = export_markdown_week(sample_posts(), MONDAY)
        self.assertIn("# Publishing calendar: 2026-12-07 to 2026-12-13", text)
        self.assertIn("## Monday 2026-12-07", text)
        self.assertIn("- 09:00 [x] (scheduled) Morning launch, with comma", text)
        self.assertIn("- 21:00 [tiktok] (scheduled) Evening tour", text)
        self.assertIn("- No posts scheduled.", text)
        self.assertIn("## Unscheduled drafts", text)
        self.assertIn("- [linkedin] (draft) Untimed draft", text)

    def test_markdown_excludes_outside_week(self):
        posts = sample_posts() + [
            Post(
                platform="x",
                content="Next week",
                scheduled_at=datetime(2026, 12, 20, 9, 0),
                status=PostStatus.SCHEDULED,
                id="p9",
            )
        ]
        text = export_markdown_week(posts, MONDAY)
        self.assertNotIn("Next week", text)

    def test_markdown_escapes_pipes(self):
        posts = [
            Post(
                platform="x",
                content="a | b",
                scheduled_at=datetime(2026, 12, 7, 9, 0),
                status=PostStatus.SCHEDULED,
                id="px",
            )
        ]
        self.assertIn("a \\| b", export_markdown_week(posts, MONDAY))


if __name__ == "__main__":
    unittest.main()
