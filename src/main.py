#!/usr/bin/env python3
"""
main.py - Command-line shell for the COMP3011 Search Engine Tool.

Commands:
  build          Crawl the website, build and save the index.
  load           Load a previously saved index from disk.
  print <word>   Print the inverted index entry for <word>.
  find <query>   Find pages containing all words in <query>.
  help           Show this help message.
  exit / quit    Exit the shell.
"""

import sys
import os

# Ensure src/ is on the path when run directly
sys.path.insert(0, os.path.dirname(__file__))

from crawler import crawl, BASE_URL
from indexer import build_index, save_index, load_index, INDEX_FILE
from search import find_pages, print_postings

BANNER = r"""
  ____                      _     _____             _
 / ___|  ___  __ _ _ __ ___| |__ | ____|_ __   __ _(_)_ __   ___
 \___ \ / _ \/ _` | '__/ __| '_ \|  _| | '_ \ / _` | | '_ \ / _ \
  ___) |  __/ (_| | | | (__| | | | |___| | | | (_| | | | | |  __/
 |____/ \___|\__,_|_|  \___|_| |_|_____|_| |_|\__, |_|_| |_|\___|
                                               |___/
  COMP3011 Search Engine  |  quotes.toscrape.com
  Type 'help' for a list of commands.
"""


def cmd_build() -> dict:
    print(f"\n  Starting crawl of {BASE_URL} …")
    print(f"  (Politeness window: 6 s between requests)\n")
    pages = crawl(BASE_URL, verbose=True)
    print(f"\n  Crawled {len(pages)} page(s). Building index …")
    index = build_index(pages)
    print(f"  Index built: {len(index)} unique words.")
    save_index(index, INDEX_FILE)
    return index


def cmd_load() -> dict:
    try:
        return load_index(INDEX_FILE)
    except FileNotFoundError as e:
        print(f"  [ERROR] {e}")
        return {}


def cmd_print(index: dict, args: list[str]) -> None:
    if not args:
        print("  Usage: print <word>")
        return
    if not index:
        print("  [ERROR] No index loaded. Run 'build' or 'load' first.")
        return
    print_postings(index, args[0])


def cmd_find(index: dict, args: list[str]) -> None:
    if not args:
        print("  Usage: find <word> [word2] …")
        return
    if not index:
        print("  [ERROR] No index loaded. Run 'build' or 'load' first.")
        return

    query = " ".join(args)
    results = find_pages(index, query)

    if not results:
        print(f"\n  No pages found for query: '{query}'\n")
        return

    print(f"\n  Results for '{query}' — {len(results)} page(s) found:\n")
    for rank, (url, score) in enumerate(results, start=1):
        print(f"  {rank:>3}. [score={score:.2f}]  {url}")
    print()


def show_help() -> None:
    print("""
  Commands:
    build              Crawl the site, build and save the index.
    load               Load an existing index from disk.
    print <word>       Show the inverted index entry for <word>.
    find <query>       Find pages containing all words in <query>.
    help               Show this message.
    exit / quit        Exit the shell.
""")


def main() -> None:
    print(BANNER)
    index: dict = {}

    while True:
        try:
            raw = input("  > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n  Goodbye!")
            sys.exit(0)

        if not raw:
            continue

        parts = raw.split()
        command = parts[0].lower()
        args = parts[1:]

        if command == "build":
            index = cmd_build()
        elif command == "load":
            index = cmd_load()
        elif command == "print":
            cmd_print(index, args)
        elif command == "find":
            cmd_find(index, args)
        elif command in ("help", "?"):
            show_help()
        elif command in ("exit", "quit", "q"):
            print("  Goodbye!")
            sys.exit(0)
        else:
            print(f"  Unknown command: '{command}'. Type 'help' for a list.")


if __name__ == "__main__":
    main()