"""Tests for confusable-skeleton normalisation."""

import unittest

from lookalikeseeker.skeleton import (
    confusable_chars,
    has_fullwidth,
    has_zero_width,
    is_mixed_script,
    scripts_in,
    skeleton,
)


class TestSkeletonBasics(unittest.TestCase):
    def test_plain_word_unchanged(self):
        self.assertEqual(skeleton("fleetzone"), "fleetzone")

    def test_casefolded(self):
        self.assertEqual(skeleton("FleetZone"), "fleetzone")

    def test_leading_at_stripped(self):
        self.assertEqual(skeleton("@fleetzone"), "fleetzone")

    def test_separators_stripped(self):
        self.assertEqual(skeleton("fleet-zone"), "fleetzone")
        self.assertEqual(skeleton("fleet_zone"), "fleetzone")
        self.assertEqual(skeleton("fleet.zone"), "fleetzone")
        self.assertEqual(skeleton("fleet zone"), "fleetzone")

    def test_empty(self):
        self.assertEqual(skeleton(""), "")


class TestDigitLeet(unittest.TestCase):
    def test_zero_to_o(self):
        self.assertEqual(skeleton("fleetz0ne"), "fleetzone")

    def test_one_to_l(self):
        self.assertEqual(skeleton("f1eetzone"), "fleetzone")

    def test_three_to_e(self):
        self.assertEqual(skeleton("fl33tzone"), "fleetzone")

    def test_four_to_a(self):
        self.assertEqual(skeleton("4pple"), "apple")

    def test_five_to_s(self):
        self.assertEqual(skeleton("5upport"), "support")

    def test_seven_to_t(self):
        self.assertEqual(skeleton("flee7zone"), "fleetzone")

    def test_two_to_z(self):
        self.assertEqual(skeleton("fleet2one"), "fleetzone")

    def test_at_to_a(self):
        # internal @ folds to a (a leading @ is the handle marker, stripped)
        self.assertEqual(skeleton("s@le"), "sale")


class TestMultiChar(unittest.TestCase):
    def test_rn_to_m(self):
        self.assertEqual(skeleton("rnicrosoft"), skeleton("microsoft"))

    def test_vv_to_w(self):
        self.assertEqual(skeleton("vvhatsapp"), "whatsapp")

    def test_cl_to_d(self):
        self.assertEqual(skeleton("cliscord"), skeleton("discord"))


class TestCyrillic(unittest.TestCase):
    def test_cyrillic_a(self):
        self.assertEqual(skeleton("аpple"), "apple")

    def test_cyrillic_e(self):
        self.assertEqual(skeleton("fleеtzone"), "fleetzone")

    def test_cyrillic_o(self):
        self.assertEqual(skeleton("fleetzоne"), "fleetzone")

    def test_cyrillic_full_apple(self):
        # аррӏе — the xn--80ak6aa92e homograph of "apple"
        self.assertEqual(skeleton("аррӏе"), "apple")

    def test_cyrillic_uppercase(self):
        self.assertEqual(skeleton("АPPLE"), "apple")


class TestGreek(unittest.TestCase):
    def test_greek_omicron(self):
        self.assertEqual(skeleton("fleetzοne"), "fleetzone")

    def test_greek_alpha(self):
        self.assertEqual(skeleton("αpple"), "apple")

    def test_greek_rho(self):
        self.assertEqual(skeleton("aρple"), "apple")


class TestUnicodeForms(unittest.TestCase):
    def test_fullwidth_folds(self):
        self.assertEqual(skeleton("ｆｌｅｅｔｚｏｎｅ"), "fleetzone")

    def test_zero_width_stripped(self):
        self.assertEqual(skeleton("fleet\u200bzone"), "fleetzone")

    def test_accents_stripped(self):
        self.assertEqual(skeleton("fléetzone"), "fleetzone")

    def test_i_folds_to_l(self):
        self.assertEqual(skeleton("instagram"), skeleton("lnstagram"))


class TestDetectors(unittest.TestCase):
    def test_has_zero_width(self):
        self.assertTrue(has_zero_width("fleet\u200bzone"))
        self.assertFalse(has_zero_width("fleetzone"))

    def test_has_fullwidth(self):
        self.assertTrue(has_fullwidth("ｆleetzone"))
        self.assertFalse(has_fullwidth("fleetzone"))

    def test_mixed_script(self):
        self.assertTrue(is_mixed_script("fleеtzone"))  # Cyrillic е
        self.assertFalse(is_mixed_script("fleetzone"))
        self.assertFalse(is_mixed_script("аррӏе"))  # pure Cyrillic

    def test_scripts_in(self):
        self.assertEqual(scripts_in("fleetzone"), {"latin"})
        self.assertEqual(scripts_in("fleеtzone"), {"latin", "cyrillic"})

    def test_confusable_chars(self):
        self.assertEqual(confusable_chars("f1eetzone"), ["1"])
        self.assertEqual(confusable_chars("fleetzone"), [])
        self.assertIn("е", confusable_chars("fleеtzone"))


if __name__ == "__main__":
    unittest.main()
