"""
search.py - Query processing and ranked retrieval.

Ranking strategy:
  For a single-term query, pages are ranked by term frequency (freq).
  For a multi-term query, pages that contain ALL terms are ranked by the
  sum of their per-term frequencies (simple TF-based scoring).
  Pages missing any term are excluded.
"""

import math
from indexer import tokenise


def _score(index: dict, words: list[str], url: str) -> float:
    """
    Compute a simple TF * log(df) score for a URL given a list of query words.
    Higher is better.
    """
    total = 0.0
    num_docs = sum(len(postings) for postings in index.values()) or 1  # rough N
    for word in words:
        postings = index.get(word, {})
        if url not in postings:
            return -1.0  # missing a term → exclude
        tf = postings[url]["freq"]
        df = len(postings)
        idf = math.log((num_docs + 1) / (df + 1)) + 1  # smoothed IDF
        total += tf * idf
    return total


def find_pages(index: dict, query: str) -> list[tuple[str, float]]:
    """
    Search the index for the query string.
    Returns a list of (url, score) tuples sorted by descending score.
    Pages must contain ALL query words to be returned.
    """
    words = tokenise(query)
    if not words:
        return []

    # Candidate URLs: intersection across all query terms
    candidate_sets = [set(index.get(w, {}).keys()) for w in words]
    if not all(candidate_sets):
        return []

    candidates = candidate_sets[0].intersection(*candidate_sets[1:])

    scored = []
    for url in candidates:
        score = _score(index, words, url)
        if score >= 0:
            scored.append((url, score))

    scored.sort(key=lambda x: x[1], reverse=True)
    return scored


def print_postings(index: dict, word: str) -> None:
    """Print the inverted index entry for a single word."""
    word = word.lower().strip()
    postings = index.get(word)
    if postings is None:
        print(f"  '{word}' not found in the index.")
        return

    print(f"\n  Inverted index for '{word}' ({len(postings)} page(s)):\n")
    for url, stats in sorted(postings.items(), key=lambda x: -x[1]["freq"]):
        freq = stats["freq"]
        positions = stats["positions"]
        preview = positions[:5]
        more = f" ... (+{len(positions)-5} more)" if len(positions) > 5 else ""
        print(f"    URL      : {url}")
        print(f"    Frequency: {freq}")
        print(f"    Positions: {preview}{more}\n")