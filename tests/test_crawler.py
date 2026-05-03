"""
test_crawler.py - Unit tests for crawler.py

These tests use unittest.mock to avoid making any real network requests.
Run from the repo root with:  python -m pytest tests/ -v
"""

import unittest
from unittest.mock import patch, MagicMock
import sys
import os

# Allow imports from src/
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from crawler import extract_links, extract_text_content, BASE_URL
from bs4 import BeautifulSoup


def make_soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "html.parser")


class TestExtractLinks(unittest.TestCase):
    """Tests for the extract_links() function."""

    def test_extracts_internal_link(self):
        soup = make_soup('<a href="/page/2/">Next</a>')
        links = extract_links(soup, BASE_URL)
        self.assertTrue(any("/page/2/" in l for l in links))

    def test_ignores_external_link(self):
        soup = make_soup('<a href="https://google.com">Google</a>')
        links = extract_links(soup, BASE_URL)
        self.assertEqual(links, [])

    def test_resolves_relative_url(self):
        soup = make_soup('<a href="/author/Einstein/">Einstein</a>')
        links = extract_links(soup, BASE_URL)
        expected = BASE_URL + "/author/Einstein/"
        self.assertIn(expected, links)

    def test_no_links_returns_empty(self):
        soup = make_soup("<p>No links here.</p>")
        links = extract_links(soup, BASE_URL)
        self.assertEqual(links, [])

    def test_strips_fragment(self):
        soup = make_soup('<a href="/page/#section">Link</a>')
        links = extract_links(soup, BASE_URL)
        for link in links:
            self.assertNotIn("#", link)

    def test_multiple_links(self):
        html = '<a href="/a/">A</a><a href="/b/">B</a><a href="/c/">C</a>'
        soup = make_soup(html)
        links = extract_links(soup, BASE_URL)
        self.assertEqual(len(links), 3)

    def test_duplicate_links_included(self):
        # extract_links returns all occurrences; deduplication is the crawler's job
        html = '<a href="/page/">A</a><a href="/page/">B</a>'
        soup = make_soup(html)
        links = extract_links(soup, BASE_URL)
        self.assertEqual(len(links), 2)


class TestExtractTextContent(unittest.TestCase):
    """Tests for the extract_text_content() function."""

    def test_returns_visible_text(self):
        soup = make_soup("<p>Hello world</p>")
        text = extract_text_content(soup)
        self.assertIn("Hello world", text)

    def test_strips_script_tags(self):
        soup = make_soup("<p>Hello</p><script>alert('hi')</script>")
        text = extract_text_content(soup)
        self.assertNotIn("alert", text)

    def test_strips_style_tags(self):
        soup = make_soup("<p>Hello</p><style>body { color: red; }</style>")
        text = extract_text_content(soup)
        self.assertNotIn("color", text)

    def test_empty_page(self):
        soup = make_soup("")
        text = extract_text_content(soup)
        self.assertEqual(text.strip(), "")

    def test_nested_tags_flattened(self):
        soup = make_soup("<div><p><strong>Deep</strong> text</p></div>")
        text = extract_text_content(soup)
        self.assertIn("Deep", text)
        self.assertIn("text", text)


class TestCrawlIntegration(unittest.TestCase):
    """Integration-style tests for crawl() using mocked HTTP responses."""

    @patch("crawler.get_page")
    @patch("crawler.time.sleep")  # suppress the politeness delay
    def test_crawl_visits_linked_pages(self, mock_sleep, mock_get_page):
        page1_html = '<html><body><p>Hello</p><a href="/page2/">Next</a></body></html>'
        page2_html = "<html><body><p>World</p></body></html>"

        def side_effect(url, session):
            if url == BASE_URL:
                return make_soup(page1_html)
            elif url == BASE_URL + "/page2/":
                return make_soup(page2_html)
            return None

        mock_get_page.side_effect = side_effect

        from crawler import crawl
        pages = crawl(BASE_URL, verbose=False)

        self.assertIn(BASE_URL, pages)
        self.assertIn(BASE_URL + "/page2/", pages)

    @patch("crawler.get_page", return_value=None)
    @patch("crawler.time.sleep")
    def test_crawl_handles_failed_page(self, mock_sleep, mock_get_page):
        from crawler import crawl
        pages = crawl(BASE_URL, verbose=False)
        # Failed page should not appear in results
        self.assertEqual(pages, {})

    @patch("crawler.time.sleep")
    @patch("crawler.get_page")
    def test_crawl_no_duplicate_visits(self, mock_get_page, mock_sleep):
        # Page links back to itself — should only be visited once
        html = f'<html><body><a href="{BASE_URL}">self</a></body></html>'
        mock_get_page.return_value = make_soup(html)

        from crawler import crawl
        pages = crawl(BASE_URL, verbose=False)
        self.assertEqual(len(pages), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)