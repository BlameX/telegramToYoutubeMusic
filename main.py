#!/usr/bin/env python3
"""
Telegram → YouTube Liker

Usage:
    python main.py scrape       Scrape the Telegram channel and populate the database
    python main.py like         Process pending songs and like them on YouTube
    python main.py stats        Show database statistics
    python main.py preview      Preview pending songs (dry run, no API calls)
    python main.py init         Initialize/reset the database only
"""

import sys
import logging
from database import init_db, get_pending_songs, get_stats
from telegram_scraper import run_scraper
from youtube_liker import run_liker

# ── Logging setup ──────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("app.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger("main")


def cmd_scrape():
    logger.info("═" * 60)
    logger.info("STARTING TELEGRAM SCRAPE")
    logger.info("═" * 60)
    count = run_scraper()
    logger.info("Inserted %d new songs into the database.", count)
    cmd_stats()


def cmd_like():
    init_db()
    logger.info("═" * 60)
    logger.info("STARTING YOUTUBE LIKER")
    logger.info("═" * 60)
    run_liker()


def cmd_stats():
    init_db()
    stats = get_stats()
    print("\n" + "═" * 40)
    print("  DATABASE STATISTICS")
    print("═" * 40)
    print(f"  Total songs:   {stats.get('total', 0)}")
    print(f"  Pending:       {stats.get('pending', 0)}")
    print(f"  Liked:         {stats.get('liked', 0)}")
    print(f"  Skipped:       {stats.get('skipped', 0)}")
    print(f"  Failed:        {stats.get('failed', 0)}")
    print("═" * 40 + "\n")


def cmd_preview():
    init_db()
    songs = get_pending_songs(limit=20)
    if not songs:
        print("No pending songs.")
        return
    print(f"\nNext {len(songs)} pending songs:\n")
    for i, song in enumerate(songs, 1):
        print(f"  {i:3d}. {song['cleaned_name']}")
        if song["cleaned_name"] != song["original_name"]:
            print(f"       (raw: {song['original_name']})")
    print()


def cmd_init():
    init_db()
    logger.info("Database initialized.")


COMMANDS = {
    "scrape": cmd_scrape,
    "like": cmd_like,
    "stats": cmd_stats,
    "preview": cmd_preview,
    "init": cmd_init,
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(1)

    command = sys.argv[1]
    COMMANDS[command]()


if __name__ == "__main__":
    main()
