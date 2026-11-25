"""Shared normalization and bounded input helpers."""
import re
import unicodedata
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from config import DISPLAY_TIMEZONE


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).replace("\u00a0", " ")
    return "\n".join(re.sub(r"[ \t]+", " ", line).strip()
                     for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")).strip()


def comparison_text(text: str) -> str:
    return re.sub(r"[^\w\s]", " ", normalize_text(text).lower()).strip()


def lexical_tokens(text: str) -> list[str]:
    """Small plural-normalization heuristic; not a full linguistic lemmatizer."""
    tokens = re.findall(r"\b\w\w+\b", text.lower())
    return [t[:-3] + "y" if len(t) > 4 and t.endswith("ies") else
            t[:-1] if len(t) > 4 and t.endswith("s") and not t.endswith(("ss", "us", "is")) else t
            for t in tokens]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def format_local_datetime(value: str | None) -> str:
    """Display saved timestamps as DD MM YYYY and local 12-hour time."""
    if not value:
        return "-"
    try:
        timestamp = datetime.fromisoformat(value)
    except ValueError:
        return "-"
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    return timestamp.astimezone(ZoneInfo(DISPLAY_TIMEZONE)).strftime("%d %m %Y, %I:%M %p")
