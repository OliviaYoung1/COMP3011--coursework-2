"""
test_indexer.py - Unit tests for indexer.py

Run from the repo root with:  python -m pytest tests/ -v
"""

import unittest
import json
import tempfile
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from indexer import tokenise, build_index, save_index, load_index


# ---------------------------------------------------------------------------
# Shared fixture
# ---------------------------------------------------------------------------

SAMPLE_PAGES = {
    "http://example.com/page1": "The world as we have created it is a process of our thinking.",
    "http://example.com/page2": "It is our choices that show what we truly are, far more than our abilities.",
    "http://example.com/page3": "There are only two ways to live your life. One is as though nothing is a miracle.",
}


class TestTokenise(unittest.TestCase):
    """Tests for the tokenise() function."""

    def test_lowercase(self):
        tokens = tokenise("Hello World")
        self.assertIn("hello", tokens)
        self.assertIn("world", tokens)
        self.assertNotIn("Hello", tokens)

    def test_strips_punctuation(self):
        tokens = tokenise("well, it's fine!")
        self.assertNotIn("well,", tokens)
        self.assertIn("well", tokens)

    def test_empty_string(self):
        self.assertEqual(tokenise(""), [])

    def test_numbers_stripped(self):
        tokens = tokenise("page 42 results")
        self.assertIn("page", tokens)
        self.assertIn("results", tokens)
        self.assertNotIn("42", tokens)

    def test_single_word(self):
        tokens = tokenise("hello")
        self.assertEqual(tokens, ["hello"])

    def test_whitespace_only(self):
        self.assertEqual(tokenise("   "), [])

    def test_mixed_case_normalised(self):
        tokens = tokenise("Python PYTHON python")
        self.assertEqual(tokens, ["python", "python", "python"])

    def test_hyphenated_word(self):
        # Hyphen is non-alpha, so "well-known" → ["well", "known"]
        tokens = tokenise("well-known")
        self.assertIn("well", tokens)
        self.assertIn("known", tokens)


class TestBuildIndex(unittest.TestCase):
    """Tests for the build_index() function."""

    def setUp(self):
        self.index = build_index(SAMPLE_PAGES)

    def test_word_present(self):
        self.assertIn("our", self.index)

    def test_correct_urls_for_word(self):
        postings = self.index["our"]
        self.assertIn("http://example.com/page1", postings)
        self.assertIn("http://example.com/page2", postings)

    def test_frequency_correct(self):
        # "our" appears twice in page2
        freq = self.index["our"]["http://example.com/page2"]["freq"]
        self.assertEqual(freq, 2)

    def test_frequency_single_occurrence(self):
        freq = self.index["miracle"]["http://example.com/page3"]["freq"]
        self.assertEqual(freq, 1)

    def test_positions_recorded(self):
        positions = self.index["thinking"]["http://example.com/page1"]["positions"]
        self.assertIsInstance(positions, list)
        self.assertGreater(len(positions), 0)

    def test_positions_are_integers(self):
        positions = self.index["our"]["http://example.com/page2"]["positions"]
        for p in positions:
            self.assertIsInstance(p, int)

    def test_case_insensitive_storage(self):
        # "The" in page1 should be stored as "the"
        self.assertIn("the", self.index)
        self.assertNotIn("The", self.index)

    def test_word_only_in_correct_page(self):
        # "miracle" appears only in page3
        postings = self.index.get("miracle", {})
        self.assertIn("http://example.com/page3", postings)
        self.assertNotIn("http://example.com/page1", postings)
        self.assertNotIn("http://example.com/page2", postings)

    def test_empty_pages_produces_empty_index(self):
        index = build_index({})
        self.assertEqual(index, {})

    def test_index_structure(self):
        # Each entry must have "freq" and "positions" keys
        for word, postings in self.index.items():
            for url, stats in postings.items():
                self.assertIn("freq", stats)
                self.assertIn("positions", stats)

    def test_position_count_matches_frequency(self):
        for word, postings in self.index.items():
            for url, stats in postings.items():
                self.assertEqual(stats["freq"], len(stats["positions"]))


class TestSaveAndLoadIndex(unittest.TestCase):
    """Tests for save_index() and load_index() round-trip."""

    def setUp(self):
        self.index = build_index(SAMPLE_PAGES)
        self.tmp = tempfile.NamedTemporaryFile(suffix=".json", delete=False)
        self.tmp.close()

    def tearDown(self):
        os.unlink(self.tmp.name)

    def test_save_creates_file(self):
        save_index(self.index, self.tmp.name)
        self.assertTrue(os.path.exists(self.tmp.name))

    def test_save_produces_valid_json(self):
        save_index(self.index, self.tmp.name)
        with open(self.tmp.name) as f:
            data = json.load(f)
        self.assertIsInstance(data, dict)

    def test_round_trip_preserves_data(self):
        save_index(self.index, self.tmp.name)
        loaded = load_index(self.tmp.name)
        self.assertEqual(self.index, loaded)

    def test_load_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            load_index("/tmp/definitely_does_not_exist_xyzabc.json")


if __name__ == "__main__":
    unittest.main(verbosity=2)