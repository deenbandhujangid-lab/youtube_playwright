HEADLESS = False

MAX_SCROLL = 150

MAX_RESULTS_PER_QUERY = 500

SAVE_EVERY = 25

MIN_SUBSCRIBERS = 2000

MAX_SUBSCRIBERS = 3000000

# YouTube search already targets the query city — don't require city in About page
TRUST_SEARCH_LOCATION = True

# Query already contains creator keywords — extra filter skips too many channels
REQUIRE_CREATOR_KEYWORD = False

# Fill City/State from query when About page has no location
AUTO_FILL_LOCATION = True

CREATOR_KEYWORDS = [
    "digital creator",
    "video creator",
    "vlogger",
    "influencer",
    "content creator",
    "youtuber",
]

OUTPUT_FILE = "output/youtube.xlsx"

CHECKPOINT_FILE = "output/checkpoint.json"

LOG_FILE = "logs/scraper.log"

USER_DATA_DIR = "browser/user_data"

WORKERS = 3

SCROLL_DELAY = 2

PAGE_TIMEOUT = 60000