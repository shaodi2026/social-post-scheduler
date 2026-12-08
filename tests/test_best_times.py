import unittest
from datetime import date, datetime

from social_post_scheduler import (
    next_suggested_slot,
    rules_table,
    suggest_best_times,
    suggest_for_all_platforms,
    suggest_week,
)

MONDAY = date(2026, 12, 7)
SATURDAY = date(2026, 12, 12)


class TestBestTimes(unittest.TestCase):
    def test_monday_is_actually_monday(self):
        self.assertEqual(MONDAY.weekday(), 0)
        self.assertEqual(SATURDAY.weekday(), 5)

    def test_x_weekday_slots(self):
        slots = suggest_best_times("x", MONDAY)
        self.assertEqual(
            [s.strftime("%H:%M") for s in slots], ["09:00", "12:00", "17:00"]
        )
        self.assertTrue(all(s.date() == MONDAY for s in slots))

    def test_x_weekend_differs(self):
        slots = suggest_best_times("x", SATURDAY)
        self.assertEqual([s.strftime("%H:%M") for s in slots], ["10:00", "14:00"])

    def test_linkedin_midweek_has_evening_slot(self):
        wednesday = date(2026, 12, 9)
        slots = suggest_best_times("linkedin", wednesday)
        self.assertEqual(
            [s.strftime("%H:%M") for s in slots], ["08:00", "12:00", "17:00"]
        )

    def test_alias_accepted(self):
        self.assertEqual(
            suggest_best_times("twitter", MONDAY),
            suggest_best_times("x", MONDAY),
        )

    def test_unknown_platform_rejected(self):
        with self.assertRaises(ValueError):
            suggest_best_times("myspace", MONDAY)

    def test_all_platforms_cover_five(self):
        result = suggest_for_all_platforms(MONDAY)
        self.assertEqual(
            set(result), {"x", "instagram", "tiktok", "linkedin", "youtube"}
        )
        for slots in result.values():
            self.assertTrue(slots)
            self.assertEqual(slots, sorted(slots))

    def test_suggest_week_has_seven_days(self):
        week = suggest_week("tiktok", MONDAY)
        self.assertEqual(len(week), 7)
        self.assertEqual(min(week), MONDAY)

    def test_next_suggested_slot(self):
        after = datetime(2026, 12, 7, 10, 0)
        self.assertEqual(
            next_suggested_slot("x", after), datetime(2026, 12, 7, 12, 0)
        )
        after_last = datetime(2026, 12, 7, 18, 0)
        self.assertEqual(
            next_suggested_slot("x", after_last),
            datetime(2026, 12, 8, 9, 0),
        )

    def test_rules_table_shape(self):
        table = rules_table()
        self.assertEqual(set(table), {"x", "instagram", "tiktok", "linkedin", "youtube"})
        self.assertIn("09:00", table["x"]["Mon,Tue,Wed,Thu,Fri"])


if __name__ == "__main__":
    unittest.main()
