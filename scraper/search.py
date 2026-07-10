import urllib.parse

from playwright.async_api import Page, TimeoutError

from scraper.logger import log
from scraper.utils import random_sleep


async def search_channels(page: Page, query: str):

    log.info(f"\nSearching : {query}")

    search_query = urllib.parse.quote(query)

    url = (
        f"https://www.youtube.com/results?search_query={search_query}"
    )

    await page.goto(
        url,
        wait_until="domcontentloaded",
        timeout=60000
    )

    await random_sleep(3, 5)

    # --------------------------------------------------
    # Apply Channel Filter
    # --------------------------------------------------

    try:

        await page.locator(
            'button[aria-label*="Search filters"]'
        ).click(timeout=5000)

        await random_sleep(1, 2)

        await page.get_by_text(
            "Channel",
            exact=True
        ).click(timeout=5000)

        await page.wait_for_load_state("networkidle")

        log.info("Channel filter applied")

    except Exception:

        log.warning("Channel filter not available. Continuing...")

    # --------------------------------------------------
    # Scroll
    # --------------------------------------------------

    previous = 0

    for _ in range(60):

        await page.mouse.wheel(0, 4000)

        await random_sleep(1, 2)

        current = await page.evaluate(
            "document.documentElement.scrollHeight"
        )

        if current == previous:
            break

        previous = current

    log.info("Scrolling Finished")

    # --------------------------------------------------
    # Collect URLs
    # --------------------------------------------------

    channels = set()

    locators = page.locator(
        'a[href^="/@"],a[href^="/channel/"]'
    )

    count = await locators.count()

    log.info(f"Found {count} links")

    for i in range(count):

        try:

            href = await locators.nth(i).get_attribute("href")

            if not href:
                continue

            if href.startswith("/"):

                href = "https://www.youtube.com" + href

            href = href.split("?")[0]
            href = href.split("#")[0]

            if (
                "/watch" in href
                or "/shorts/" in href
                or "/playlist" in href
            ):
                continue

            channels.add(href)

        except Exception:
            continue

    channels = sorted(channels)

    log.info(f"Unique Channels : {len(channels)}")

    return channels