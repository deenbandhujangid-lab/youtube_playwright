import random
import asyncio


async def random_sleep(a=1.0, b=3.0):
    await asyncio.sleep(random.uniform(a, b))


def clean_text(text):

    if text is None:
        return ""

    return " ".join(text.split())