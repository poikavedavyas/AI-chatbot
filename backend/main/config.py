import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing")

if not JWT_SECRET_KEY:
    raise ValueError("JWT_SECRET_KEY is missing")


TESTING = os.getenv("TESTING", "false").lower() == "true"

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")

if TESTING:
    DB_NAME = "chatbot_test_db"
else:
    DB_NAME = os.getenv("DB_NAME", "chatbot_db")