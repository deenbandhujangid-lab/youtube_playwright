from playwright.async_api import async_playwright

from config import *

playwright = None
browser = None
context = None


async def start_browser():

    global playwright
    global browser
    global context

    playwright = await async_playwright().start()

    browser = await playwright.chromium.launch_persistent_context(

        USER_DATA_DIR,

        headless=HEADLESS,

        viewport={
            "width":1400,
            "height":900
        },

        args=[
            "--disable-blink-features=AutomationControlled"
        ]
    )

    return browser


async def close_browser():

    global browser
    global playwright

    if browser:
        await browser.close()

    if playwright:
        await playwright.stop()