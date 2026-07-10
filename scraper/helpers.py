import re


def subscriber_to_number(text):

    if not text:
        return 0

    text = text.lower()

    text = text.replace("subscribers", "")
    text = text.replace("subscriber", "")
    text = text.replace(",", "")
    text = text.strip()

    try:

        if text.endswith("k"):
            return int(float(text[:-1]) * 1000)

        if text.endswith("m"):
            return int(float(text[:-1]) * 1000000)

        return int(text)

    except:

        return 0


EMAIL_REGEX = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"

PHONE_REGEX = r"(\+?\d[\d\s\-]{8,15}\d)"