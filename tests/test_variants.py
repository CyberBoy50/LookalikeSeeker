"""Tests for lookalike-variant generation."""

import unittest

from lookalikeseeker.scorer import parse
from lookalikeseeker.variants import generate_variants


class TestVariants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.variants = generate_variants(parse("fleetzone"), limit=200)
        cls.texts = [v.text for v in cls.variants]

    def test_no_duplicates(self):
        lowered = [t.casefold() for t in self.texts]
        self.assertEqual(len(lowered), len(set(lowered)))

    def test_brand_itself_excluded(self):
        self.assertNotIn("fleetzone", [t.casefold() for t in self.texts])

    def test_sorted_worst_first(self):
        scores = [v.verdict.score for v in self.variants]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_limit_respected(self):
        few = generate_variants(parse("fleetzone"), limit=5)
        self.assertEqual(len(few), 5)

    def test_homoglyph_variant_present(self):
        self.assertIn("f1eetzone", self.texts)

    def test_separator_variant_present(self):
        self.assertTrue(any("-" in t or "_" in t for t in self.texts))

    def test_affix_variant_present(self):
        self.assertTrue(any("official" in t for t in self.texts))

    def test_domain_form_present(self):
        self.assertIn("fleetzone.com", self.texts)

    def test_all_scored(self):
        for v in self.variants:
            self.assertGreaterEqual(v.verdict.score, 0)
            self.assertLessEqual(v.verdict.score, 100)
            self.assertIn(v.verdict.verdict,
                          ("CRITICAL", "HIGH", "MEDIUM", "LOW"))

    def test_top_variant_is_critical(self):
        self.assertEqual(self.variants[0].verdict.verdict, "CRITICAL")

    def test_categories_present(self):
        categories = {v.category for v in self.variants}
        self.assertIn("homoglyph swap", categories)
        self.assertIn("affix impersonation", categories)
        self.assertIn("domain form", categories)


class TestDomainBrandVariants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.variants = generate_variants(parse("fleetzone.com"), limit=300)
        cls.texts = [v.text for v in cls.variants]

    def test_tld_swap_present(self):
        self.assertIn("fleetzone.net", self.texts)

    def test_own_tld_not_a_swap(self):
        swaps = [v for v in self.variants if v.category == "TLD swap"]
        self.assertTrue(all(not v.text.endswith(".com") for v in swaps))

    def test_label_variants_keep_tld(self):
        self.assertIn("f1eetzone.com", self.texts)

    def test_own_subdomain_scores_low(self):
        own = [v for v in self.variants if v.text == "app.fleetzone.com"]
        self.assertTrue(own)
        self.assertEqual(own[0].verdict.verdict, "LOW")


if __name__ == "__main__":
    unittest.main()
