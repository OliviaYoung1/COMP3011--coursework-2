"""
indexer.py - Builds and stores an inverted index.

Index structure (JSON):
{
  "word": {
    "url1": {"freq": int, "positions": [int, ...]},
    "url2": {"freq": int, "positions": [int, ...]},
    ...
  },
  ...
}
"""

import re
import json
from pathlib import Path

INDEX_FILE = "index.json"


def tokenise(text: str) -> list[str]:
    """
    Lowercase the text, then split on any non-alphabetic character.
    Returns a flat list of tokens (empty strings filtered out).
    """
    text = text.lower()
    tokens = re.split(r"[^a-z]+", text)
    return [t for t in tokens if t]


def build_index(pages: dict[str, str]) -> dict[str, dict[str, dict]]:
    """
    Given a mapping of URL -> raw text, build and return an inverted index.
    Each entry stores frequency and the list of word positions for every page.
    """
    index: dict[str, dict[str, dict]] = {}

    for url, text in pages.items():
        tokens = tokenise(text)
        for position, word in enumerate(tokens):
            if word not in index:
                index[word] = {}
            if url not in index[word]:
                index[word][url] = {"freq": 0, "positions": []}
            index[word][url]["freq"] += 1
            index[word][url]["positions"].append(position)

    return index


def save_index(index: dict, filepath: str = INDEX_FILE) -> None:
    """Serialise the index to a JSON file."""
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(index, f, indent=2, ensure_ascii=False)
    print(f"  Index saved to '{filepath}' ({path.stat().st_size // 1024} KB).")


def load_index(filepath: str = INDEX_FILE) -> dict:
    """Load and return the index from a JSON file."""
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(
            f"Index file '{filepath}' not found. Run 'build' first."
        )
    with path.open("r", encoding="utf-8") as f:
        index = json.load(f)
    print(f"  Index loaded from '{filepath}' ({len(index)} unique words).")
    return index