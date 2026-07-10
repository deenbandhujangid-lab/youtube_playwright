import asyncio
import os
from collections import defaultdict
from datetime import datetime

import pandas as pd

from config import (
    AUTO_FILL_LOCATION,
    CREATOR_KEYWORDS,
    MAX_SUBSCRIBERS,
    MIN_SUBSCRIBERS,
    OUTPUT_FILE,
    REQUIRE_CREATOR_KEYWORD,
    SAVE_EVERY,
    TRUST_SEARCH_LOCATION,
)
from scraper.browser import start_browser
from scraper.browser import close_browser
from scraper.search import search_channels
from scraper.details import get_channel_details
from scraper.location import (
    channel_matches_query_location,
    extract_location_from_query,
    infer_state_from_city,
)


def matches_creator_keyword(details, query):

    text = " ".join([
        details.get("Description") or "",
        details.get("Channel Name") or "",
        query,
    ]).lower()

    return any(keyword in text for keyword in CREATOR_KEYWORDS)


def fill_location(details, query_city, query_state):

    if not AUTO_FILL_LOCATION:
        return details

    if not details.get("City") and query_city:
        details["City"] = query_city

    if not details.get("State"):
        if query_state:
            details["State"] = query_state
        elif details.get("City"):
            details["State"] = infer_state_from_city(details["City"])

    return details


EXCEL_COLUMNS = [
    "Query",
    "Search City",
    "Search State",
    "City",
    "State",
    "Channel Name",
    "Subscribers",
    "Subscriber Count",
    "Email",
    "Phone",
    "Description",
    "Channel URL",
]


def build_dataframe(all_channels):

    df = pd.DataFrame(all_channels)

    if df.empty:
        return df

    df.drop_duplicates(subset=["Channel URL"], inplace=True)

    if "Subscriber Count" in df.columns:
        df.sort_values(by="Subscriber Count", ascending=False, inplace=True)

    existing = [c for c in EXCEL_COLUMNS if c in df.columns]
    return df[existing]


def save_to_excel(all_channels, filename):

    df = build_dataframe(all_channels)

    if df.empty:
        return None

    os.makedirs("output", exist_ok=True)
    df.to_excel(filename, index=False)

    return filename


def print_skip_summary(skip_stats):

    print("-" * 80)
    print("Skip summary:")
    print(f"  Low subscribers (<{MIN_SUBSCRIBERS}): {skip_stats['low_subscribers']}")
    print(f"  High subscribers (>{MAX_SUBSCRIBERS}): {skip_stats['high_subscribers']}")
    print(f"  Location mismatch: {skip_stats['location']}")
    print(f"  No creator keyword: {skip_stats['creator_keyword']}")


async def main():

    browser = await start_browser()
    page = browser.pages[0]

    # -------------------------
    # Read Queries
    # -------------------------

    with open("queries.txt", encoding="utf-8") as f:
        queries = [x.strip() for x in f if x.strip()]

    all_channels = []

    # Duplicate channel URLs
    seen_urls = set()
    skip_stats = defaultdict(int)
    saved_count = 0
    interrupted = False

    os.makedirs("output", exist_ok=True)
    session_file = os.path.join(
        "output",
        f"youtube_channels_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
    )

    def persist_progress(reason=""):

        saved_path = save_to_excel(all_channels, session_file)

        if saved_path:
            latest = save_to_excel(all_channels, OUTPUT_FILE)
            count = len(build_dataframe(all_channels))
            label = f" ({reason})" if reason else ""
            print(f"\nExcel saved{label}: {saved_path}")
            print(f"Latest copy: {latest} — {count} channels")

        return saved_path

    try:

        # -------------------------
        # Search Every Query
        # -------------------------

        for query in queries:

            query_city, query_state = extract_location_from_query(query)

            print("=" * 80)
            print("Searching:", query)

            if query_city or query_state:
                print(f"Target location: {query_city or '-'}, {query_state or '-'}")

            channels = await search_channels(page, query)

            print(f"Found {len(channels)} channel urls")

            for url in channels:

                # Skip duplicate URLs
                if url in seen_urls:
                    continue

                seen_urls.add(url)

                print("\nChecking :", url)

                details = await get_channel_details(
                    page,
                    url,
                    query
                )

                if not details:
                    continue

                print(details)

                sub_count = details.get("Subscriber Count", 0)

                if sub_count < MIN_SUBSCRIBERS:
                    skip_stats["low_subscribers"] += 1
                    print(f"Skipped (<{MIN_SUBSCRIBERS} Subscribers) — count: {sub_count}")
                    continue

                if sub_count > MAX_SUBSCRIBERS:
                    skip_stats["high_subscribers"] += 1
                    print(f"Skipped (>{MAX_SUBSCRIBERS} Subscribers)")
                    continue

                if not channel_matches_query_location(
                    details,
                    query,
                    trust_search=TRUST_SEARCH_LOCATION,
                ):
                    skip_stats["location"] += 1
                    target = query_city or query_state or "location"
                    print(f"Skipped (Not matching {target})")
                    continue

                if REQUIRE_CREATOR_KEYWORD and not matches_creator_keyword(details, query):
                    skip_stats["creator_keyword"] += 1
                    print("Skipped (No creator keyword)")
                    continue

                details = fill_location(details, query_city, query_state)
                details["Query"] = query

                all_channels.append(details)
                saved_count += 1
                print(f"Saved ({saved_count}) — {sub_count} subscribers")

                if saved_count == 1 or saved_count % SAVE_EVERY == 0:
                    persist_progress("auto-save")

    except KeyboardInterrupt:
        interrupted = True
        print("\n\nStopped by user — saving collected data...")

    # -------------------------
    # Save Excel
    # -------------------------

    finally:

        if all_channels:
            persist_progress("final save" if not interrupted else "stopped early")

            df = build_dataframe(all_channels)
            print("\n")
            print("=" * 80)
            print("Total Unique Channels :", len(df))
            print_skip_summary(skip_stats)
            print("=" * 80)
        else:
            print("\nNo channels found.")
            print_skip_summary(skip_stats)
            print("=" * 80)

        if not interrupted:
            input("\nPress ENTER to close...")

        await close_browser()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nExit.")