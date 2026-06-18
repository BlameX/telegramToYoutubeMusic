# 🎵 Telegram → YouTube Liker

Automatically scrape audio files from a Telegram channel and like the matching songs on YouTube — hands-free, API-safe, and crash-resilient.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![YouTube API](https://img.shields.io/badge/YouTube-Data%20API%20v3-red?logo=youtube&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram-Telethon-26A5E4?logo=telegram&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

---

## 🤔 What Is This?

If you've built up a massive music collection in a Telegram channel and want those same songs in your YouTube **Liked Videos** playlist — this tool does it automatically.

It connects to your Telegram channel, extracts all audio file metadata, cleans up the messy filenames, searches YouTube for each track, and hits the "Like" button via the official API.

## ⚡ Features

- **Telegram Scraping** — Extracts artist & title from audio messages using Telethon
- **Smart Metadata Cleaning** — Regex engine strips channel tags (`@channel`), bitrates (`320kbps`), URLs, file extensions, and other junk from filenames
- **YouTube OAuth2** — Uses official Google API with your account (no browser automation, no ban risk)
- **Crash-Resilient** — SQLite database tracks every song's status. If the script crashes or quota runs out, it picks up exactly where it left off
- **Rate-Limited by Design** — Respects YouTube's 10,000 daily quota. Processes ~60-120 songs per run, then safely exits
- **Duplicate Detection** — Checks if a video is already liked before wasting quota on it

## 📐 Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Telegram   │────▶│   SQLite DB  │────▶│  YouTube API │
│   Channel    │     │  (songs.db)  │     │   (OAuth2)   │
└──────────────┘     └──────────────┘     └──────────────┘
   Scrape &             Track status         Search &
   Clean metadata       per song             Like videos
```

Each song goes through this pipeline:

| Step | Action | Quota Cost |
|------|--------|-----------|
| 1 | Search YouTube for the cleaned track name | 100 |
| 2 | Check if already liked (`getRating`) | 1 |
| 3 | Like the video (`rate`) | 50 |
| **Total** | | **101–151 per song** |

Daily API limit: **10,000 units** → ~66–99 songs per day depending on how many are already liked.

## 🚀 Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/BlameX/telegramToYoutubeMusic.git
cd telegramToYoutubeMusic

python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Get Telegram Credentials

1. Go to [my.telegram.org/apps](https://my.telegram.org/apps)
2. Log in → Click **"API development tools"**
3. Create an app → Copy **API ID** and **API Hash**

### 3. Get YouTube OAuth2 Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project → Enable **YouTube Data API v3**
3. Go to **APIs & Services → Credentials**
4. Click **+ CREATE CREDENTIALS → OAuth client ID**
5. Set up the **OAuth consent screen** (add your email as a test user)
6. Application type: **Desktop app** → Create
7. **Download the JSON** file → Save as `client_secret.json` in the project root

### 4. Configure

```bash
cp .env.example .env
```

Edit `.env`:

```env
TELEGRAM_API_ID=12345678
TELEGRAM_API_HASH=abcdef1234567890abcdef1234567890
TELEGRAM_CHANNEL=your_channel_username
GOOGLE_CLIENT_SECRET_FILE=client_secret.json
```

### 5. Run

```bash
# Step 1: Scrape your Telegram channel (one-time)
python main.py scrape

# Step 2: Preview what was found
python main.py preview

# Step 3: Start liking on YouTube
python main.py like

# Check progress anytime
python main.py stats
```

## 📋 Commands

| Command | Description |
|---------|-------------|
| `python main.py scrape` | Scrape Telegram channel → save songs to database |
| `python main.py like` | Process pending songs → search & like on YouTube |
| `python main.py stats` | Show database statistics (pending/liked/skipped/failed) |
| `python main.py preview` | Preview next 20 pending songs (no API calls) |
| `python main.py init` | Initialize/reset the database |

## 🔄 Daily Workflow

The YouTube API quota resets daily at **midnight Pacific Time**. Just run this once per day:

```bash
python main.py like
```

It automatically picks up where it left off. For 2,500 songs, expect completion in **~3-4 weeks**.

## 🗂️ Project Structure

```
telegramToYoutubeMusic/
├── main.py               # CLI entry point
├── config.py             # Configuration loader (.env)
├── database.py           # SQLite database layer
├── cleaner.py            # Regex metadata cleaner
├── telegram_scraper.py   # Telethon channel scraper
├── youtube_liker.py      # YouTube API integration
├── requirements.txt      # Python dependencies
├── .env.example          # Environment template
├── .gitignore            # Keeps secrets out of git
└── SETUP.md              # Detailed setup instructions
```

## 🔒 Security

The following files are **gitignored** and never uploaded:

- `.env` — Your API keys
- `client_secret.json` — Google OAuth2 credentials
- `youtube_token.json` — YouTube auth token
- `*.session` — Telegram session files
- `songs.db` — Your local database

## ⚠️ Quota & Rate Limits

| Constraint | Value |
|-----------|-------|
| YouTube daily quota | 10,000 units |
| Cost per search | 100 units |
| Cost per like | 50 units |
| Cost per rating check | 1 unit |
| Songs per day (approx.) | 60–120 |
| Quota reset time | Midnight PT |

If the quota is exceeded mid-run, the script catches the `403 Quota Exceeded` error, saves the database state, and exits cleanly. No data is lost.

## 📄 License

MIT — do whatever you want with it.
