from loguru import logger
import os

os.makedirs("logs", exist_ok=True)

logger.remove()

logger.add(
    "logs/scraper.log",
    rotation="10 MB",
    retention="10 days",
    level="INFO"
)

logger.add(
    lambda msg: print(msg, end="")
)

log = logger