"""
Inspect saved Nairaland HTML to find the selectors we need.

Strategy: Nairaland's section pages list threads as links pointing to
/<numeric-id>/<slug> URLs. If we find all anchor tags whose href matches
that pattern, we have our thread links. Then we look at the surrounding
HTML to see what class/structure we should target in the real scraper.
"""

import re
from pathlib import Path
from bs4 import BeautifulSoup

HTML_PATH = Path(__file__).parent.parent / "evals" / "nairaland_raw" / "crime_page1.html"


def main() -> None:
    html = HTML_PATH.read_text(encoding="utf-8")
    soup = BeautifulSoup(html, "html.parser")

    # Nairaland thread URLs follow the pattern /<digits>/<slug>
    # e.g. /8147892/fake-bvn-reactivation-scam-warning
    thread_pattern = re.compile(r"^/\d+/[a-z0-9\-]+")

    all_links = soup.find_all("a", href=True)
    thread_links = [a for a in all_links if thread_pattern.match(a["href"])]

    print(f"Total anchor tags: {len(all_links)}")
    print(f"Links matching thread pattern: {len(thread_links)}")

    if not thread_links:
        print("\nNo thread-pattern links found. The URL structure might be different.")
        print("Sample of first 10 hrefs found:")
        for a in all_links[:10]:
            print(f"  {a.get('href')}")
        return

    # Show the first 10 thread links and their parent structure
    print("\nFirst 10 thread links (URL + title text):")
    for a in thread_links[:10]:
        title = a.get_text(strip=True)[:80]
        print(f"  href={a['href']}")
        print(f"  text='{title}'")
        # Walk up 2 levels to see what structure contains them
        parent = a.parent
        grandparent = parent.parent if parent else None
        if parent:
            print(f"  parent: <{parent.name} class={parent.get('class')}>")
        if grandparent:
            print(f"  grandparent: <{grandparent.name} class={grandparent.get('class')}>")
        print()


if __name__ == "__main__":
    main()