import re
from playwright.async_api import Page

from scraper.location import (
    detect_channel_location,
    extract_location_from_query,
    infer_state_from_city,
)

SUBSCRIBER_REGEX = re.compile(
    r"([\d.,]+(?:\s*[KkMmBb]|(?:\s*(?:lakh|lac|crore|cr|thousand))?))\s*subscribers?",
    re.I,
)

EMAIL_REGEX = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"

PHONE_REGEX = r"(?:\+91[\-\s]?)?(?:0)?[6-9]\d{9}"


def subscriber_to_number(text):

    if not text:
        return 0

    text = text.lower()

    text = (
        text.replace("subscribers", "")
            .replace("subscriber", "")
            .replace(",", "")
            .strip()
    )

    try:

        if "crore" in text or re.search(r"\bcr\b", text):
            num = re.sub(r"[^\d.]", "", text.split("crore")[0].split("cr")[0])
            return int(float(num) * 10000000)

        if "lakh" in text or "lac" in text:
            num = re.sub(r"[^\d.]", "", text.split("lakh")[0].split("lac")[0])
            return int(float(num) * 100000)

        if "thousand" in text:
            num = re.sub(r"[^\d.]", "", text.split("thousand")[0])
            return int(float(num) * 1000)

        if "k" in text:
            return int(float(re.sub(r"[^\d.]", "", text)) * 1000)

        if "m" in text:
            return int(float(re.sub(r"[^\d.]", "", text)) * 1000000)

        if "b" in text:
            return int(float(re.sub(r"[^\d.]", "", text)) * 1000000000)

        return int(float(re.sub(r"[^\d.]", "", text) or 0))

    except:
        return 0


def parse_subscriber_text(text):

    if not text:
        return ""

    match = SUBSCRIBER_REGEX.search(text)
    if match:
        return match.group(0).strip()

    return ""


async def extract_subscribers(page):

    subscribers = ""

    try:
        await page.wait_for_selector(
            "yt-page-header-renderer, #subscriber-count, yt-content-metadata-view-model",
            timeout=8000,
        )
    except:
        pass

    selectors = [
        "#subscriber-count",
        "yt-formatted-string#subscriber-count",
        "yt-content-metadata-view-model .yt-content-metadata-view-model__metadata-text",
        "yt-content-metadata-view-model span",
        "#metadata span",
        "yt-page-header-view-model span",
    ]

    for selector in selectors:

        try:

            texts = await page.locator(selector).all_inner_texts()

            for t in texts:

                parsed = parse_subscriber_text(t)

                if parsed:
                    return parsed

        except:
            pass

    try:

        header_text = await page.locator("yt-page-header-renderer").first.inner_text(timeout=3000)
        parsed = parse_subscriber_text(header_text)

        if parsed:
            return parsed

    except:
        pass

    try:

        sub_text = await page.evaluate("""() => {
            function findSubscriberText(obj, depth = 0) {
                if (!obj || depth > 14) return null;

                if (typeof obj === "object") {
                    if (obj.subscriberCountText) {
                        const sct = obj.subscriberCountText;
                        if (sct.simpleText) return sct.simpleText;
                        if (sct.runs && sct.runs[0] && sct.runs[0].text) {
                            return sct.runs[0].text;
                        }
                    }

                    for (const key of Object.keys(obj)) {
                        const result = findSubscriberText(obj[key], depth + 1);
                        if (result) return result;
                    }
                }

                return null;
            }

            if (window.ytInitialData) {
                const found = findSubscriberText(window.ytInitialData);
                if (found) return found;
            }

            return null;
        }""")

        parsed = parse_subscriber_text(sub_text or "")

        if parsed:
            return parsed

    except:
        pass

    try:

        body = await page.locator("body").inner_text()
        parsed = parse_subscriber_text(body)

        if parsed:
            return parsed

    except:
        pass

    return subscribers


async def get_channel_details(page: Page, channel_url: str, query=""):

    try:

        #############################################
        # HOME PAGE
        #############################################

        await page.goto(
            channel_url,
            wait_until="domcontentloaded"
        )

        await page.wait_for_timeout(4000)

        #############################################
        # CHANNEL NAME
        #############################################

        channel_name = ""

        for selector in [

            "#page-header h1",
            "#channel-name",
            "yt-dynamic-text-view-model h1",
            "h1"

        ]:

            try:

                txt = await page.locator(selector).first.inner_text(timeout=1500)

                if txt.strip():

                    channel_name = txt.strip()

                    break

            except:
                pass

        #############################################
        # SUBSCRIBERS
        #############################################

        subscribers = await extract_subscribers(page)
        subscriber_count = subscriber_to_number(subscribers)

        #############################################
        # ABOUT PAGE
        #############################################

        about_url = channel_url.rstrip("/") + "/about"

        await page.goto(
            about_url,
            wait_until="domcontentloaded"
        )

        await page.wait_for_timeout(4000)

        body = await page.locator("body").inner_text()

        #############################################
        # DESCRIPTION
        #############################################

        description = ""

        try:

            description = await page.locator(
                "#description"
            ).inner_text()

        except:
            pass

        full_text = body + "\n" + description

        if not subscribers:
            subscribers = parse_subscriber_text(full_text)
            subscriber_count = subscriber_to_number(subscribers)

        if subscriber_count == 0:
            about_subscribers = await extract_subscribers(page)
            if about_subscribers:
                subscribers = about_subscribers
                subscriber_count = subscriber_to_number(subscribers)

        #############################################
        # EMAIL
        #############################################

        emails = sorted(
            set(
                re.findall(
                    EMAIL_REGEX,
                    full_text,
                    re.I
                )
            )
        )

        #############################################
        # PHONE
        #############################################

        phones = sorted(
            set(
                re.findall(
                    PHONE_REGEX,
                    full_text
                )
            )
        )

        #############################################
        # WEBSITE
        #############################################

        website = ""

        try:

            links = await page.locator("a").evaluate_all(
                """els => els.map(e=>e.href)"""
            )

            for l in links:

                if not l:
                    continue

                if "youtube.com" in l:
                    continue

                if "instagram.com" in l:
                    continue

                if "facebook.com" in l:
                    continue

                if l.startswith("http"):

                    website = l

                    break

        except:
            pass

        #############################################
        # INSTAGRAM
        #############################################

        instagram = ""

        try:

            for l in links:

                if "instagram.com" in l:

                    instagram = l

                    break

        except:
            pass

        #############################################
        # FACEBOOK
        #############################################

        facebook = ""

        try:

            for l in links:

                if "facebook.com" in l:

                    facebook = l

                    break

        except:
            pass

        #############################################
        # CITY STATE
        #############################################

        channel_city, channel_state = detect_channel_location(full_text)
        query_city, query_state = extract_location_from_query(query)

        city = channel_city or query_city
        state = channel_state or query_state or infer_state_from_city(city)

        #############################################

        return {

            "Channel Name": channel_name,

            "Subscribers": subscribers,

            "Subscriber Count": subscriber_count,

            "Email": ", ".join(emails),

            "Phone": ", ".join(phones),

            "Website": website,

            "Instagram": instagram,

            "Facebook": facebook,

            "Channel City": channel_city,

            "Channel State": channel_state,

            "Search City": query_city,

            "Search State": query_state,

            "City": city,

            "State": state,

            "Description": description,

            "Channel URL": channel_url

        }

    except Exception as e:

        print(e)

        return {

            "Channel Name": "",

            "Subscribers": "",

            "Subscriber Count": 0,

            "Email": "",

            "Phone": "",

            "Website": "",

            "Instagram": "",

            "Facebook": "",

            "City": "",

            "State": "",

            "Description": "",

            "Channel URL": channel_url

        }