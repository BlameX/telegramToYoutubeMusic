import re
import logging

logger = logging.getLogger(__name__)

# Patterns to strip from audio filenames / metadata
_PATTERNS: list[tuple[str, str]] = [
    # URLs
    (r"https?://\S+", ""),
    # Telegram channel tags  @channel_name
    (r"@[\w]+", ""),
    # Bitrate markers like 128kbps, 320 kbps, 192Kbps
    (r"\b\d{2,3}\s?[kK][bB]?[pP][sS]\b", ""),
    # File extensions
    (r"\.(mp3|m4a|flac|ogg|wav|aac|opus|wma)\b", ""),
    # Square bracket blocks [anything]
    (r"\[.*?\]", ""),
    # Parenthesized junk: (Official Video), (Lyrics), (HQ), (128), etc.
    (r"\(\s*(official\s*(video|audio|music\s*video)|lyrics?|hq|hd|audio|video|\d{2,3}\s*k?b?p?s?)\s*\)", ""),
    # Leading/trailing track numbers  01. or 01 - or #01
    (r"^[#]?\d{1,3}[\.\)\-\s]+", ""),
    # Underscores to spaces
    (r"_", " "),
    # Multiple dashes to single dash
    (r"\s*-{2,}\s*", " - "),
    # Multiple spaces
    (r"\s{2,}", " "),
]

# Compile for performance
_COMPILED = [(re.compile(p, re.IGNORECASE), r) for p, r in _PATTERNS]


def clean_track_name(raw: str) -> str:
    """
    Clean a raw audio filename/metadata string to extract 'Artist - Title'.
    """
    text = raw.strip()

    for pattern, replacement in _COMPILED:
        text = pattern.sub(replacement, text)

    text = text.strip(" -–—.")

    # If there's no separator, try to infer from common patterns
    # e.g. "ArtistName TrackTitle" — we can't do much here, just return as-is
    if not text:
        logger.warning("Cleaning resulted in empty string for: %r", raw)
        return raw.strip()

    return text


def extract_artist_title(cleaned: str) -> tuple[str, str]:
    """
    Try to split 'Artist - Title' into components.
    Returns (artist, title) or (cleaned, '') if no separator found.
    """
    # Try various separators: ' - ', ' – ', ' — '
    for sep in [" - ", " – ", " — ", " _ "]:
        if sep in cleaned:
            parts = cleaned.split(sep, 1)
            return parts[0].strip(), parts[1].strip()
    return cleaned, ""
