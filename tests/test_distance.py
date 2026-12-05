"""Tests for edit distance and keyboard-typo analysis."""

import unittest

from lookalikeseeker.distance import (
    are_keyboard_neighbours,
    doubled_letter_only_diff,
    levenshtein,
    similarity_ratio,
    single_edit_kind,
)


class TestLevenshtein(unittest.TestCase):
    def test_identical(self):
        self.assertEqual(levenshtein("fleetzone", "fleetzone"), 0)

    def test_empty_left(self):
        self.assertEqual(levenshtein("", "abc"), 3)

    def test_empty_right(self):
        self.assertEqual(levenshtein("abc", ""), 3)

    def test_both_empty(self):
        self.assertEqual(levenshtein("", ""), 0)

    def test_substitution(self):
        self.assertEqual(levenshtein("cat", "cut"), 1)

    def test_insertion(self):
        self.assertEqual(levenshtein("fleetzone", "fleetzzone"), 1)

    def test_deletion(self):
        self.assertEqual(levenshtein("fleetzone", "fletzone"), 1)

    def test_classic_kitten_sitting(self):
        self.assertEqual(levenshtein("kitten", "sitting"), 3)

    def test_symmetric(self):
        self.assertEqual(levenshtein("abc", "yabd"), levenshtein("yabd", "abc"))

    def test_two_edits(self):
        self.assertEqual(levenshtein("fleetzone", "fletzome"), 2)


class TestSimilarityRatio(unittest.TestCase):
    def test_identical_is_one(self):
        self.assertEqual(similarity_ratio("abc", "abc"), 1.0)

    def test_empty_is_one(self):
        self.assertEqual(similarity_ratio("", ""), 1.0)

    def test_half(self):
        self.assertAlmostEqual(similarity_ratio("abcd", "abxy"), 0.5)

    def test_unrelated_low(self):
        self.assertLess(similarity_ratio("fleetzone", "bluesky"), 0.5)


class TestKeyboard(unittest.TestCase):
    def test_horizontal_neighbours(self):
        self.assertTrue(are_keyboard_neighbours("f", "g"))
        self.assertTrue(are_keyboard_neighbours("g", "f"))

    def test_vertical_neighbours(self):
        self.assertTrue(are_keyboard_neighbours("f", "r"))

    def test_far_keys_not_neighbours(self):
        self.assertFalse(are_keyboard_neighbours("f", "p"))

    def test_same_key_not_neighbour(self):
        self.assertFalse(are_keyboard_neighbours("f", "f"))


class TestSingleEditKind(unittest.TestCase):
    def test_identical_none(self):
        self.assertIsNone(single_edit_kind("abc", "abc"))

    def test_substitution(self):
        # z -> p are not QWERTY neighbours
        self.assertEqual(single_edit_kind("fleetzone", "fleetpone"), "substitution")

    def test_keyboard_substitution(self):
        # z and x are QWERTY neighbours
        self.assertEqual(single_edit_kind("fleetzone", "fleetxone"),
                         "keyboard-substitution")

    def test_transposition(self):
        self.assertEqual(single_edit_kind("fleetzone", "feletzone"), "transposition")

    def test_insertion(self):
        self.assertEqual(single_edit_kind("fleetzone", "fleetzzone"), "insertion")

    def test_deletion(self):
        self.assertEqual(single_edit_kind("fleetzone", "fletzone"), "deletion")

    def test_two_edits_none(self):
        self.assertIsNone(single_edit_kind("fleetzone", "fletzome"))


class TestDoubledLetter(unittest.TestCase):
    def test_doubled(self):
        self.assertTrue(doubled_letter_only_diff("fleetzone", "fleetzzone"))

    def test_undoubled(self):
        self.assertTrue(doubled_letter_only_diff("fleetzone", "fletzone"))

    def test_plain_insertion_not_doubled(self):
        self.assertFalse(doubled_letter_only_diff("fleetzone", "fleetxzone"))

    def test_identical_false(self):
        self.assertFalse(doubled_letter_only_diff("fleetzone", "fleetzone"))


if __name__ == "__main__":
    unittest.main()
