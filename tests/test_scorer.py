"""Tests for candidate scoring rules and verdicts."""

import unittest

from lookalikeseeker.models import verdict_for_score
from lookalikeseeker.scorer import decode_label, looks_like_domain, parse, score_candidate


def verdict(brand, candidate):
    return score_candidate(parse(brand), candidate)


def rule_ids(v):
    return {s.rule_id for s in v.signals}


class TestVerdictBands(unittest.TestCase):
    def test_bands(self):
        self.assertEqual(verdict_for_score(100), "CRITICAL")
        self.assertEqual(verdict_for_score(90), "CRITICAL")
        self.assertEqual(verdict_for_score(89), "HIGH")
        self.assertEqual(verdict_for_score(70), "HIGH")
        self.assertEqual(verdict_for_score(69), "MEDIUM")
        self.assertEqual(verdict_for_score(40), "MEDIUM")
        self.assertEqual(verdict_for_score(39), "LOW")
        self.assertEqual(verdict_for_score(0), "LOW")


class TestExactAndSkeleton(unittest.TestCase):
    def test_exact_match(self):
        v = verdict("fleetzone", "fleetzone")
        self.assertEqual(v.score, 100)
        self.assertIn("LS-002", rule_ids(v))

    def test_exact_match_case_insensitive(self):
        v = verdict("fleetzone", "FleetZone")
        self.assertIn("LS-002", rule_ids(v))

    def test_exact_match_at_handle(self):
        v = verdict("@fleetzone", "fleetzone")
        self.assertIn("LS-002", rule_ids(v))

    def test_leet_skeleton_critical(self):
        v = verdict("fleetzone", "f1eetzone")
        self.assertEqual(v.verdict, "CRITICAL")
        self.assertIn("LS-001", rule_ids(v))
        self.assertIn("LS-005", rule_ids(v))

    def test_double_leet_critical(self):
        v = verdict("fleetzone", "fl33tzone")
        self.assertEqual(v.verdict, "CRITICAL")

    def test_cyrillic_skeleton_critical(self):
        v = verdict("fleetzone", "fleеtzone")
        self.assertEqual(v.verdict, "CRITICAL")
        self.assertIn("LS-006", rule_ids(v))

    def test_separator_only(self):
        v = verdict("fleetzone", "fleet-zone")
        self.assertEqual(v.verdict, "CRITICAL")
        self.assertIn("LS-010", rule_ids(v))

    def test_zero_width_boosts(self):
        v = verdict("fleetzone", "fleet\u200bzone")
        self.assertIn("LS-007", rule_ids(v))
        self.assertEqual(v.score, 100)

    def test_fullwidth(self):
        v = verdict("fleetzone", "ｆleetzone")
        self.assertIn("LS-008", rule_ids(v))
        self.assertEqual(v.verdict, "CRITICAL")


class TestEditDistance(unittest.TestCase):
    def test_distance_one_high(self):
        v = verdict("fleetzone", "fleetpone")
        self.assertIn("LS-003", rule_ids(v))
        self.assertEqual(v.verdict, "HIGH")

    def test_keyboard_typo_bonus(self):
        v = verdict("fleetzone", "fleetxone")
        self.assertIn("LS-014", rule_ids(v))
        plain = verdict("fleetzone", "fleetpone")
        self.assertGreater(v.score, plain.score)

    def test_transposition_bonus(self):
        v = verdict("fleetzone", "feletzone")
        self.assertIn("LS-014", rule_ids(v))

    def test_doubled_letter(self):
        v = verdict("fleetzone", "fleetzzone")
        self.assertIn("LS-016", rule_ids(v))
        self.assertEqual(v.verdict, "HIGH")

    def test_distance_two_medium(self):
        v = verdict("fleetzone", "fletzome")
        self.assertIn("LS-004", rule_ids(v))
        self.assertEqual(v.verdict, "MEDIUM")

    def test_unrelated_low(self):
        v = verdict("fleetzone", "bluesky")
        self.assertEqual(v.verdict, "LOW")
        self.assertEqual(v.score, 0)
        self.assertEqual(v.signals, [])

    def test_short_brand_distance_scaled(self):
        v = verdict("abc", "abd")
        self.assertIn("LS-003", rule_ids(v))
        self.assertLess(v.score, 78)


class TestAffix(unittest.TestCase):
    def test_suffix_affix(self):
        v = verdict("fleetzone", "fleetzone_official")
        self.assertIn("LS-009", rule_ids(v))
        self.assertEqual(v.verdict, "HIGH")

    def test_prefix_affix(self):
        v = verdict("fleetzone", "support-fleetzone")
        self.assertIn("LS-009", rule_ids(v))

    def test_affix_no_separator(self):
        v = verdict("fleetzone", "fleetzoneofficial")
        self.assertIn("LS-009", rule_ids(v))

    def test_non_affix_extra_not_affix_rule(self):
        v = verdict("fleetzone", "fleetzonexyz")
        self.assertNotIn("LS-009", rule_ids(v))

    def test_containment_rule(self):
        v = verdict("fleetzone", "fleetzonexyz")
        self.assertIn("LS-015", rule_ids(v))
        self.assertEqual(v.verdict, "MEDIUM")


class TestDomains(unittest.TestCase):
    def test_tld_swap(self):
        v = verdict("fleetzone.com", "fleetzone.net")
        self.assertIn("LS-011", rule_ids(v))
        self.assertEqual(v.verdict, "CRITICAL")

    def test_same_tld_exact_domain(self):
        v = verdict("fleetzone.com", "fleetzone.com")
        self.assertIn("LS-002", rule_ids(v))

    def test_brand_as_subdomain(self):
        v = verdict("fleetzone", "fleetzone.com.evil.example")
        self.assertIn("LS-012", rule_ids(v))
        self.assertEqual(v.verdict, "CRITICAL")

    def test_brand_subdomain_simple(self):
        v = verdict("fleetzone", "fleetzone.evil.com")
        self.assertIn("LS-012", rule_ids(v))

    def test_own_subdomain_not_impersonation(self):
        v = verdict("fleetzone.com", "app.fleetzone.com")
        self.assertIn("LS-017", rule_ids(v))
        self.assertEqual(v.verdict, "LOW")

    def test_domain_label_skeleton_match(self):
        v = verdict("fleetzone", "fleetzone.net")
        self.assertIn("LS-001", rule_ids(v))
        self.assertNotIn("LS-010", rule_ids(v))

    def test_domain_affix(self):
        v = verdict("fleetzone.com", "fleetzoneofficial.com")
        self.assertIn("LS-009", rule_ids(v))

    def test_url_cleaned(self):
        v = verdict("fleetzone", "https://f1eetzone.com/login")
        self.assertEqual(v.verdict, "CRITICAL")


class TestPunycode(unittest.TestCase):
    def test_decode_known(self):
        self.assertEqual(decode_label("xn--80ak6aa92e"), "аррӏе")

    def test_decode_non_punycode_none(self):
        self.assertIsNone(decode_label("fleetzone"))

    def test_decode_invalid_none(self):
        self.assertIsNone(decode_label("xn--!!!"))

    def test_punycode_lookalike_critical(self):
        v = verdict("apple", "xn--80ak6aa92e.com")
        self.assertIn("LS-013", rule_ids(v))
        self.assertEqual(v.verdict, "CRITICAL")
        self.assertEqual(v.decoded, "аррӏе.com")

    def test_punycode_unrelated_not_flagged(self):
        # xn--n3h = ☃ (snowman); decodes fine but is not a brand lookalike
        v = verdict("fleetzone", "xn--n3h.com")
        self.assertNotIn("LS-013", rule_ids(v))
        self.assertEqual(v.verdict, "LOW")


class TestParsing(unittest.TestCase):
    def test_looks_like_domain(self):
        self.assertTrue(looks_like_domain("fleetzone.com"))
        self.assertTrue(looks_like_domain("https://fleetzone.com/path"))
        self.assertFalse(looks_like_domain("fleetzone"))
        self.assertFalse(looks_like_domain("@fleetzone"))
        self.assertFalse(looks_like_domain("fleet zone"))

    def test_parse_domain_core(self):
        p = parse("fleetzone.com")
        self.assertTrue(p.is_domain)
        self.assertEqual(p.core, "fleetzone")
        self.assertEqual(p.tld, "com")

    def test_parse_handle(self):
        p = parse("@fleetzone")
        self.assertFalse(p.is_domain)
        self.assertEqual(p.core_skeleton, "fleetzone")

    def test_brand_domain_vs_handle_candidate(self):
        v = verdict("fleetzone.com", "f1eetzone")
        self.assertEqual(v.verdict, "CRITICAL")


if __name__ == "__main__":
    unittest.main()
