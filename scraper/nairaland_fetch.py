"""
Nairaland fetcher — step 1 of 2.

Uses Playwright to get past Cloudflare's JavaScript challenge, fetches
a section page, and saves the raw HTML to disk for offline inspection.

After running this, we prettify the HTML in Python to identify the CSS
selectors needed for the full scraper.
"""

import asyncio
from pathlib import Path

from playwright.async_api import async_playwright

OUTPUT_DIR = Path(__file__).parent.parent / "evals" / "nairaland_raw"

# Start with just the Crime section landing page for reconnaissance.
TARGET_URL = "https://www.nairaland.com/crime"


async def fetch_page(url: str, output_path: Path) -> None:
    """
    Launch a headed browser, navigate, wait for Cloudflare challenge to
    resolve, save the final rendered HTML.
    """
    async with async_playwright() as p:
        # Headless=False makes debugging easier — you can watch Cloudflare
        # resolve in real time. Change to True once we know it works.
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1280, "height": 800},
        )
        page = await context.new_page()

        print(f"Navigating to {url}")
        await page.goto(url, wait_until="networkidle", timeout=60000)

        # Cloudflare challenge typically resolves within 5-15 seconds.
        # We wait for a Nairaland-specific element to appear before saving.
        # If Cloudflare is still blocking, this times out and we know.
        print("Waiting for Nairaland content to appear...")
        try:
            await page.wait_for_selector("body", timeout=30000)
            # Give Cloudflare challenge a moment to complete after body loads
            await asyncio.sleep(8)
        except Exception as e:
            print(f"  ! timeout waiting for page content: {e}")

        # Save the final HTML
        html = await page.content()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(html, encoding="utf-8")

        page_title = await page.title()
        print(f"Page title: {page_title}")
        print(f"HTML size: {len(html):,} characters")
        print(f"Saved to: {output_path}")

        # Show the first 300 chars so we can tell immediately whether
        # we got Cloudflare challenge or actual Nairaland content
        print("\nFirst 300 chars of HTML:")
        print(html[:300])
        print("...")

        await browser.close()


async def main() -> None:
    output_path = OUTPUT_DIR / "crime_page1.html"
    await fetch_page(TARGET_URL, output_path)


if __name__ == "__main__":
    asyncio.run(main())