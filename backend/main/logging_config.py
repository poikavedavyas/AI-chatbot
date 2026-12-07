import logging
from pathlib import Path
from logging.handlers import RotatingFileHandler


# Create logs directory
BASE_DIR = Path(__file__).resolve().parent
LOG_DIR = BASE_DIR / "logs"

LOG_DIR.mkdir(exist_ok=True)


# Create logger
logger = logging.getLogger("chatbot")

logger.setLevel(logging.INFO)

logger.propagate = False


# Log format
formatter = logging.Formatter(
    "%(asctime)s - %(levelname)s - %(message)s"
)


# Console handler
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)


# File handler
file_handler = RotatingFileHandler(
    LOG_DIR / "chatbot.log",
    maxBytes=5 * 1024 * 1024,
    backupCount=3,
    encoding="utf-8"
)

file_handler.setFormatter(formatter)


# Attach handlers only once
if not logger.handlers:
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)