# Telegram → YouTube Liker — Setup Guide

## 1. Get Telegram API Credentials

1. Go to [https://my.telegram.org/apps](https://my.telegram.org/apps)
2. Log in with your phone number
3. Click **"API development tools"**
4. Fill in:
   - **App title**: anything (e.g. `YTLiker`)
   - **Short name**: anything (e.g. `ytliker`)
   - **Platform**: Desktop
5. Click **Create application**
6. Copy your **API ID** (number) and **API Hash** (hex string)

## 2. Get Google OAuth2 Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select existing)
3. Enable the **YouTube Data API v3**:
   - Navigate to **APIs & Services → Library**
   - Search for "YouTube Data API v3"
   - Click **Enable**
4. Create OAuth credentials:
   - Navigate to **APIs & Services → Credentials**
   - Click **+ CREATE CREDENTIALS → OAuth client ID**
   - If prompted, configure the **OAuth consent screen**:
     - User type: **External** (or Internal for Workspace)
     - App name: anything
     - Add your email as a test user
   - Application type: **Desktop app**
   - Name: anything
   - Click **Create**
5. Click **Download JSON** on the created credential
6. Save it as `client_secret.json` in the project root

> **Important**: While your app is in "Testing" mode on the OAuth consent screen,
> only users you add as "Test users" can authenticate. Add your own Google email.

## 3. Install & Configure

```bash
# Create a virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

Create a `.env` file from the template:

```bash
copy .env.example .env
```

Edit `.env` and fill in your values:

```env
TELEGRAM_API_ID=12345678
TELEGRAM_API_HASH=abcdef1234567890abcdef1234567890
TELEGRAM_CHANNEL=your_channel_username
GOOGLE_CLIENT_SECRET_FILE=client_secret.json
DAILY_CAP=60
```

For `TELEGRAM_CHANNEL`, use:
- The channel **username** (without @), e.g. `musicchannel`
- Or the channel **numeric ID**, e.g. `-1001234567890`

## 4. Usage

### Step 1: Scrape Telegram channel

```bash
python main.py scrape
```

First run will ask you to log in to Telegram (phone number + code).
The session is saved locally so you only need to do this once.

### Step 2: Preview what was found

```bash
python main.py preview
```

### Step 3: Like videos on YouTube

```bash
python main.py like
```

First run will open a browser for Google OAuth2 login.
The token is saved locally so you only need to do this once.

This processes up to 60 songs per run (configurable via `DAILY_CAP`).
Run it **once per day** to stay within YouTube API quota limits.

### Step 4: Check progress

```bash
python main.py stats
```

## 5. Daily Workflow

Run this once per day:

```bash
python main.py like
```

It will pick up where it left off, processing the next batch of pending songs.

**Estimated timeline**: For 10,000 songs at 60/day = ~167 days.

## 6. Quota Math

| Action         | Quota Cost | Per Song |
|---------------|-----------|----------|
| Search         | 100       | 1        |
| getRating      | 1         | 1        |
| rate (like)    | 50        | 0-1      |
| **Total/song** |           | **101-151** |

Daily limit: 10,000 units → safe cap of 60 songs/day (~9,060 units max).
