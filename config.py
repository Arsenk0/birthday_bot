import os
from dotenv import load_dotenv  # type: ignore

load_dotenv()

TELEGRAM_TOKEN: str = os.getenv("TELEGRAM_TOKEN", "")
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
OWNER_ID: int = int(os.getenv("OWNER_ID", "0"))

if not TELEGRAM_TOKEN:
    raise ValueError("TELEGRAM_TOKEN не вказано в .env")
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY не вказано в .env")
if not OWNER_ID:
    raise ValueError("OWNER_ID не вказано в .env")
