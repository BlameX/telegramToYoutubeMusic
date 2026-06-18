import asyncio
import logging
from telethon import TelegramClient
from telethon.tl.types import DocumentAttributeAudio, DocumentAttributeFilename
from config import Config
from database import insert_song, init_db
from cleaner import clean_track_name

logger = logging.getLogger(__name__)


def _extract_audio_name(message) -> str | None:
    """Extract the best available name from a Telegram audio message."""
    if not message.media or not hasattr(message.media, "document"):
        return None

    doc = message.media.document
    if doc is None:
        return None

    # Check MIME type
    mime = getattr(doc, "mime_type", "") or ""
    if not mime.startswith("audio/"):
        return None

    performer = None
    title = None
    filename = None

    for attr in doc.attributes:
        if isinstance(attr, DocumentAttributeAudio):
            performer = attr.performer
            title = attr.title
        elif isinstance(attr, DocumentAttributeFilename):
            filename = attr.file_name

    # Prefer structured performer/title over filename
    if performer and title:
        return f"{performer} - {title}"
    elif title:
        return title
    elif filename:
        return filename

    return None


async def scrape_channel() -> int:
    """
    Connect to Telegram, iterate through the channel, extract audio messages,
    clean them, and insert into the database.
    Returns the count of newly inserted songs.
    """
    init_db()

    client = TelegramClient(
        Config.SESSION_NAME,
        Config.TELEGRAM_API_ID,
        Config.TELEGRAM_API_HASH,
    )

    inserted = 0
    total_audio = 0

    async with client:
        logger.info("Connected to Telegram. Scraping channel: %s", Config.TELEGRAM_CHANNEL)

        channel = await client.get_entity(Config.TELEGRAM_CHANNEL)

        async for message in client.iter_messages(channel):
            raw_name = _extract_audio_name(message)
            if raw_name is None:
                continue

            total_audio += 1
            cleaned = clean_track_name(raw_name)

            if insert_song(original_name=raw_name, cleaned_name=cleaned):
                inserted += 1

            if total_audio % 100 == 0:
                logger.info("Processed %d audio messages so far (%d new)...", total_audio, inserted)

    logger.info(
        "Scraping complete. Found %d audio messages, inserted %d new songs.",
        total_audio,
        inserted,
    )
    return inserted


def run_scraper() -> int:
    """Synchronous entry point for the Telegram scraper."""
    return asyncio.run(scrape_channel())
