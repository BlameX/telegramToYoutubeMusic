import os
import sys
import logging
import time
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

from config import Config
from database import get_pending_songs, update_song_status, get_stats

logger = logging.getLogger(__name__)


class QuotaExhaustedError(Exception):
    """Raised when the YouTube API daily quota is exceeded."""
    pass


def _get_youtube_service():
    """Authenticate and return a YouTube API service object."""
    creds = None

    # Load saved token
    if os.path.exists(Config.YOUTUBE_TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(
            Config.YOUTUBE_TOKEN_FILE, Config.YOUTUBE_SCOPES
        )

    # Refresh or re-authenticate
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            logger.info("Refreshing expired YouTube token...")
            creds.refresh(Request())
        else:
            if not os.path.exists(Config.GOOGLE_CLIENT_SECRET_FILE):
                logger.error(
                    "OAuth client secret file not found: %s",
                    Config.GOOGLE_CLIENT_SECRET_FILE,
                )
                logger.error(
                    "Download it from Google Cloud Console → APIs & Services → Credentials"
                )
                sys.exit(1)

            logger.info("Starting OAuth2 authentication flow...")
            flow = InstalledAppFlow.from_client_secrets_file(
                Config.GOOGLE_CLIENT_SECRET_FILE, Config.YOUTUBE_SCOPES
            )
            creds = flow.run_local_server(port=0)

        # Save for next run
        with open(Config.YOUTUBE_TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
        logger.info("YouTube token saved to %s", Config.YOUTUBE_TOKEN_FILE)

    return build("youtube", "v3", credentials=creds)


def _handle_http_error(e: HttpError, song_id: int) -> None:
    """Check if an HttpError is a quota error and raise accordingly."""
    if e.resp.status == 403:
        error_reason = ""
        if e.error_details:
            for detail in e.error_details:
                reason = detail.get("reason", "")
                if reason in ("quotaExceeded", "dailyLimitExceeded", "rateLimitExceeded"):
                    error_reason = reason
                    break

        if error_reason or "quota" in str(e).lower():
            logger.critical(
                "YouTube API quota exhausted! Reason: %s. Stopping execution.",
                error_reason or "unknown",
            )
            update_song_status(song_id, "pending", error_message=f"Quota hit: {error_reason}")
            raise QuotaExhaustedError(f"Quota exceeded: {error_reason}")

    # Non-quota error
    logger.error("YouTube API error for song %d: %s", song_id, e)
    update_song_status(song_id, "failed", error_message=str(e)[:500])


def _search_youtube(youtube, query: str) -> str | None:
    """Search YouTube and return the videoId of the top result."""
    response = youtube.search().list(
        q=query,
        part="snippet",
        type="video",
        videoCategoryId="10",  # Music category
        maxResults=1,
    ).execute()

    items = response.get("items", [])
    if not items:
        return None

    return items[0]["id"]["videoId"]


def _is_already_liked(youtube, video_id: str) -> bool:
    """Check if a video is already liked by the authenticated user."""
    response = youtube.videos().getRating(id=video_id).execute()
    items = response.get("items", [])
    if items:
        return items[0].get("rating") == "like"
    return False


def _like_video(youtube, video_id: str) -> None:
    """Like a video on YouTube."""
    youtube.videos().rate(id=video_id, rating="like").execute()


def run_liker() -> dict:
    """
    Main YouTube liker loop.
    Processes ALL pending songs until quota runs out or all are done.
    Returns stats dict.
    """
    youtube = _get_youtube_service()
    pending = get_pending_songs(limit=-1)

    if not pending:
        logger.info("No pending songs to process.")
        return get_stats()

    logger.info("Processing %d pending songs (runs until quota exhausted)...", len(pending))

    processed = 0
    liked = 0
    skipped = 0
    failed = 0

    for song in pending:
        song_id = song["id"]
        cleaned_name = song["cleaned_name"]

        logger.info(
            "[%d/%d] Processing: %s", processed + 1, len(pending), cleaned_name
        )

        try:
            # Step 1: Search YouTube
            video_id = _search_youtube(youtube, cleaned_name)

            if video_id is None:
                logger.warning("  No YouTube result found. Marking as failed.")
                update_song_status(song_id, "failed", error_message="No search results")
                failed += 1
                processed += 1
                continue

            logger.info("  Found video: https://youtube.com/watch?v=%s", video_id)

            # Step 2: Check if already liked
            if _is_already_liked(youtube, video_id):
                logger.info("  Already liked. Skipping.")
                update_song_status(song_id, "skipped", youtube_id=video_id)
                skipped += 1
                processed += 1
                continue

            # Step 3: Like the video
            _like_video(youtube, video_id)
            logger.info("  ✓ Liked successfully!")
            update_song_status(song_id, "liked", youtube_id=video_id)
            liked += 1

        except HttpError as e:
            try:
                _handle_http_error(e, song_id)
                failed += 1
            except QuotaExhaustedError:
                logger.critical("Quota exhausted after processing %d songs. Exiting safely.", processed)
                break

        except QuotaExhaustedError:
            logger.critical("Quota exhausted after processing %d songs. Exiting safely.", processed)
            break

        except Exception as e:
            logger.error("  Unexpected error: %s", e, exc_info=True)
            update_song_status(song_id, "failed", error_message=str(e)[:500])
            failed += 1

        processed += 1

        # Small delay to be polite to the API
        time.sleep(1)

    stats = get_stats()
    logger.info(
        "Session complete. Processed: %d | Liked: %d | Skipped: %d | Failed: %d",
        processed, liked, skipped, failed,
    )
    logger.info("Database totals: %s", stats)

    return stats
