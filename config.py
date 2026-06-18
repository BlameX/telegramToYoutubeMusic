import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # Telegram
    TELEGRAM_API_ID: int = int(os.getenv("TELEGRAM_API_ID", "0"))
    TELEGRAM_API_HASH: str = os.getenv("TELEGRAM_API_HASH", "")
    TELEGRAM_CHANNEL: str = os.getenv("TELEGRAM_CHANNEL", "")

    # YouTube
    GOOGLE_CLIENT_SECRET_FILE: str = os.getenv("GOOGLE_CLIENT_SECRET_FILE", "client_secret.json")
    YOUTUBE_SCOPES: list[str] = ["https://www.googleapis.com/auth/youtube"]
    YOUTUBE_TOKEN_FILE: str = "youtube_token.json"

    # Rate limiting
    QUOTA_SEARCH: int = 100  # quota cost per search
    QUOTA_RATE: int = 50     # quota cost per rate call
    QUOTA_GET_RATING: int = 1  # quota cost per getRating call
    MAX_DAILY_QUOTA: int = 10_000

    # Database
    DB_PATH: str = os.getenv("DB_PATH", "songs.db")

    # Telethon session
    SESSION_NAME: str = "telegram_session"
