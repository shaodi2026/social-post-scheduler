import unittest
from datetime import datetime

from social_post_scheduler import (
    EngagementRecord,
    format_review_report,
    generate_review_report,
    summarize_by_platform,
    summarize_by_timeslot,
    timeslot_of,
)


def sample_records():
    return [
        EngagementRecord("p1", "x", datetime(2026, 12, 7, 9, 0), 100, 10, 5),
        EngagementRecord("p2", "x", datetime(2026, 12, 7, 12, 0), 50, 5, 2),
        EngagementRecord("p3", "tiktok", datetime(2026, 12, 7, 21, 0), 900, 90, 100),
        EngagementRecord("p4", "tiktok", datetime(2026, 12, 8, 20, 0), 700, 70, 80),
    ]


class TestAnalytics(unittest.TestCase):
    def test_record_totals_and_weighting(self):
        record = EngagementRecord("p", "x", datetime(2026, 12, 7, 9, 0), 10, 3, 2)
        self.assertEqual(record.total, 15)
        self.assertEqual(record.weighted_score, 10 + 6 + 6)

    def test_negative_engagement_rejected(self):
        with self.assertRaises(ValueError):
            EngagementRecord("p", "x", datetime(2026, 12, 7, 9, 0), -1)

    def test_timeslot_boundaries(self):
        self.assertEqual(timeslot_of(0), "night")
        self.assertEqual(timeslot_of(5), "night")
        self.assertEqual(timeslot_of(6), "morning")
        self.assertEqual(timeslot_of(11), "morning")
        self.assertEqual(timeslot_of(12), "afternoon")
        self.assertEqual(timeslot_of(17), "afternoon")
        self.assertEqual(timeslot_of(18), "evening")
        self.assertEqual(timeslot_of(23), "evening")
        with self.assertRaises(ValueError):
            timeslot_of(24)

    def test_summarize_by_platform(self):
        summary = summarize_by_platform(sample_records())
        self.assertEqual(summary["x"].posts, 2)
        self.assertEqual(summary["x"].likes, 150)
        self.assertEqual(summary["tiktok"].shares, 180)
        self.assertAlmostEqual(
            summary["tiktok"].avg_weighted,
            ((900 + 180 + 300) + (700 + 140 + 240)) / 2,
        )

    def test_summarize_by_timeslot(self):
        summary = summarize_by_timeslot(sample_records())
        self.assertEqual(summary["morning"].posts, 1)
        self.assertEqual(summary["afternoon"].posts, 1)
        self.assertEqual(summary["evening"].posts, 2)
        self.assertEqual(summary["night"].posts, 0)

    def test_review_report_picks_best(self):
        report = generate_review_report(sample_records())
        self.assertEqual(report.total_posts, 4)
        self.assertEqual(report.best_platform, "tiktok")
        self.assertEqual(report.best_timeslot, "evening")
        self.assertIn(report.best_hour, (20, 21))
        self.assertTrue(report.suggestions)

    def test_review_report_empty(self):
        report = generate_review_report([])
        self.assertEqual(report.total_posts, 0)
        self.assertIsNone(report.best_platform)
        self.assertTrue(any("No engagement data" in s for s in report.suggestions))

    def test_format_review_report(self):
        text = format_review_report(generate_review_report(sample_records()))
        self.assertIn("# Engagement review", text)
        self.assertIn("Best platform: tiktok", text)
        self.assertIn("| tiktok | 2 | 1600 | 160 | 180 |", text)
        self.assertIn("## Suggestions", text)


if __name__ == "__main__":
    unittest.main()
