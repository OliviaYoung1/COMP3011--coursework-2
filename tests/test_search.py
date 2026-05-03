"""
test_search.py - Unit tests for search.py

Run from the repo root with:  python -m pytest tests/ -v
"""

import unittest
import io
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from indexer import build_index
from search import find_pages, print_postings


# ---------------------------------------------------------------------------
# Shared fixture
# ---------------------------------------------------------------------------

SAMPLE_PAGES = {
    "http://example.com/page1": "The world as we have created it is a process of our thinking.",
    "http://example.com/page2": "It is our choices that show what we truly are, far more than our abilities.",
    "http://example.com/page3": "There are only two ways to live your life. One is as though nothing is a miracle.",
}


class TestFindPages(unittest.TestCase):
    """Tests for the find_pages() function."""

    def setUp(self):
        self.index = build_index(SAMPLE_PAGES)

    # --- Single-term queries ---

    def test_single_word_found(self):
        results = find_pages(self.index, "miracle")
        urls = [url for url, _ in results]
        self.assertIn("http://example.com/page3", urls)

    def test_single_word_not_found(self):
        results = find_pages(self.index, "zzznonsenseword")
        self.assertEqual(results, [])

    def test_single_word_in_multiple_pages(self):
        # "our" appears in page1 and page2
        results = find_pages(self.index, "our")
        urls = [url for url, _ in results]
        self.assertIn("http://example.com/page1", urls)
        self.assertIn("http://example.com/page2", urls)

    # --- Multi-term queries (AND semantics) ---

    def test_multi_word_intersection(self):
        # "our" is in page1 and page2; "choices" only in page2
        results = find_pages(self.index, "our choices")
        urls = [url for url, _ in results]
        self.assertIn("http://example.com/page2", urls)
        self.assertNotIn("http://example.com/page1", urls)

    def test_multi_word_no_match(self):
        results = find_pages(self.index, "miracle choices")
        self.assertEqual(results, [])

    def test_three_word_query(self):
        # "our", "choices", "abilities" all in page2 only
        results = find_pages(self.index, "our choices abilities")
        urls = [url for url, _ in results]
        self.assertEqual(len(urls), 1)
        self.assertIn("http://example.com/page2", urls)

    # --- Case insensitivity ---

    def test_case_insensitive_query_upper(self):
        results_lower = find_pages(self.index, "miracle")
        results_upper = find_pages(self.index, "MIRACLE")
        self.assertEqual(results_lower, results_upper)

    def test_case_insensitive_query_mixed(self):
        results_lower = find_pages(self.index, "our")
        results_mixed = find_pages(self.index, "OuR")
        self.assertEqual(results_lower, results_mixed)

    # --- Ranking ---

    def test_results_sorted_descending(self):
        results = find_pages(self.index, "our")
        scores = [score for _, score in results]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_higher_frequency_ranks_first(self):
        # "our" appears twice in page2, once in page1 → page2 should rank higher
        results = find_pages(self.index, "our")
        self.assertEqual(results[0][0], "http://example.com/page2")

    def test_scores_are_positive(self):
        results = find_pages(self.index, "our")
        for _, score in results:
            self.assertGreater(score, 0)

    # --- Edge cases ---

    def test_empty_query_returns_empty(self):
        results = find_pages(self.index, "")
        self.assertEqual(results, [])

    def test_query_with_punctuation(self):
        # Punctuation is stripped by tokenise, so "miracle!" == "miracle"
        results_clean = find_pages(self.index, "miracle")
        results_punct = find_pages(self.index, "miracle!")
        self.assertEqual(results_clean, results_punct)

    def test_returns_list_of_tuples(self):
        results = find_pages(self.index, "our")
        for item in results:
            self.assertIsInstance(item, tuple)
            self.assertEqual(len(item), 2)


class TestPrintPostings(unittest.TestCase):
    """Tests for the print_postings() function."""

    def setUp(self):
        self.index = build_index(SAMPLE_PAGES)

    def _capture(self, word: str) -> str:
        buf = io.StringIO()
        sys.stdout = buf
        print_postings(self.index, word)
        sys.stdout = sys.__stdout__
        return buf.getvalue()

    def test_existing_word_shows_url(self):
        output = self._capture("our")
        self.assertIn("http://example.com/", output)

    def test_existing_word_shows_frequency(self):
        output = self._capture("our")
        self.assertIn("Frequency", output)

    def test_existing_word_shows_positions(self):
        output = self._capture("our")
        self.assertIn("Positions", output)

    def test_missing_word_shows_not_found(self):
        output = self._capture("zzznonsenseword")
        self.assertIn("not found", output)

    def test_uppercase_input_normalised(self):
        output = self._capture("OUR")
        self.assertIn("http://example.com/", output)

    def test_word_name_appears_in_output(self):
        output = self._capture("miracle")
        self.assertIn("miracle", output)


if __name__ == "__main__":
    unittest.main(verbosity=2)