"""
crawler.py - Web crawler for quotes.toscrape.com
Observes a politeness window of >= 6 seconds between requests.
"""

import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse


POLITENESS_DELAY = 6  # seconds between requests
BASE_URL = "https://quotes.toscrape.com"


def get_page(url: str, session: requests.Session) -> BeautifulSoup | None:
    """Fetch a page and return a BeautifulSoup object, or None on failure."""
    try:
        response = session.get(url, timeout=10)
        response.raise_for_status()
        return BeautifulSoup(response.text, "html.parser")
    except requests.RequestException as e:
        print(f"  [ERROR] Failed to fetch {url}: {e}")
        return None


def extract_links(soup: BeautifulSoup, base_url: str) -> list[str]:
    """Extract all internal links from a page."""
    links = []
    for tag in soup.find_all("a", href=True):
        href = tag["href"]
        full_url = urljoin(base_url, href)
        parsed = urlparse(full_url)
        # Keep only links within the same domain
        if parsed.netloc == urlparse(base_url).netloc:
            # Strip fragments and normalise
            clean = parsed._replace(fragment="").geturl()
            links.append(clean)
    return links


def extract_text_content(soup: BeautifulSoup) -> str:
    """Extract visible text from a page, ignoring scripts/styles."""
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return soup.get_text(separator=" ")


def crawl(start_url: str = BASE_URL, verbose: bool = True) -> dict[str, str]:
    """
    BFS crawl starting from start_url.
    Returns a dict mapping URL -> raw page text.
    """
    visited: set[str] = set()
    queue: list[str] = [start_url]
    pages: dict[str, str] = {}

    session = requests.Session()
    session.headers.update({"User-Agent": "COMP3011-SearchBot/1.0"})

    while queue:
        url = queue.pop(0)
        if url in visited:
            continue

        visited.add(url)
        if verbose:
            print(f"  Crawling [{len(visited)}]: {url}")

        soup = get_page(url, session)
        if soup is None:
            continue

        text = extract_text_content(soup)
        pages[url] = text

        for link in extract_links(soup, BASE_URL):
            if link not in visited and link not in queue:
                queue.append(link)

        if queue:  # politeness window – only sleep if there is a next request
            time.sleep(POLITENESS_DELAY)

    return pages