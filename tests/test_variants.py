import unittest

from social_post_scheduler import (
    PLATFORM_RULES,
    count_hashtags,
    effective_length,
    make_variant,
    make_variants,
    validate_text,
)


class TestVariants(unittest.TestCase):
    def test_short_post_unchanged_on_x(self):
        variant = make_variant("Hello world", "x", hashtags=["hi"])
        self.assertEqual(variant.text, "Hello world #hi")
        self.assertFalse(variant.truncated)
        self.assertTrue(variant.valid)

    def test_x_truncates_to_280(self):
        long_text = "word " * 200
        variant = make_variant(long_text, "x")
        self.assertTrue(variant.truncated)
        self.assertLessEqual(variant.char_count, 280)
        self.assertTrue(variant.text.endswith("…"))
        self.assertTrue(variant.valid)

    def test_hashtag_cap_per_platform(self):
        tags = [f"tag{i}" for i in range(40)]
        x_variant = make_variant("hi", "x", hashtags=tags)
        self.assertEqual(len(x_variant.hashtags), 3)
        ig_variant = make_variant("hi", "instagram", hashtags=tags)
        self.assertEqual(len(ig_variant.hashtags), 30)
        self.assertTrue(ig_variant.valid)

    def test_x_link_costs_flat_23(self):
        text = "see https://example.com/a/very/long/path/that/goes/on"
        expected = len("see ") + 23
        self.assertEqual(effective_length(text, "x"), expected)
        self.assertEqual(effective_length(text, "linkedin"), len(text))

    def test_instagram_link_becomes_bio_cta(self):
        variant = make_variant(
            "New video is live", "instagram", link="https://example.com/v"
        )
        self.assertIn("Link in bio", variant.text)
        self.assertNotIn("https://", variant.text)
        self.assertTrue(variant.valid)

    def test_clickable_platform_keeps_link(self):
        variant = make_variant(
            "New post", "linkedin", link="https://example.com/p"
        )
        self.assertIn("https://example.com/p", variant.text)

    def test_make_variants_all_platforms(self):
        variants = make_variants("Launch day", hashtags=["ship"])
        self.assertEqual(
            set(variants), {"x", "instagram", "tiktok", "linkedin", "youtube"}
        )
        for variant in variants.values():
            self.assertTrue(variant.valid, variant.issues)
            self.assertLessEqual(
                variant.char_count,
                PLATFORM_RULES[variant.platform].char_limit,
            )

    def test_validate_flags_overlong_x_post(self):
        issues = validate_text("x" * 281, "x")
        self.assertEqual(len(issues), 1)
        self.assertIn("too long", issues[0])

    def test_validate_flags_too_many_hashtags(self):
        issues = validate_text("hi #a #b #c #d", "x")
        self.assertTrue(any("hashtags" in issue for issue in issues))

    def test_validate_flags_raw_link_on_instagram(self):
        issues = validate_text("watch https://example.com/v now", "instagram")
        self.assertTrue(any("clickable" in issue for issue in issues))

    def test_count_hashtags(self):
        self.assertEqual(count_hashtags("a #one b #two"), 2)

    def test_empty_content_rejected(self):
        with self.assertRaises(ValueError):
            make_variant("  ", "x")


if __name__ == "__main__":
    unittest.main()
