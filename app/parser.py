import json
import re
from datetime import datetime
from typing import Iterable, Optional

from app.models import WatchEvent

YOUTUBE_VIDEO_ID_PATTERNS = [
    re.compile(r"(?:youtube\.com/watch\?(?:[^&]*&)*v=)([A-Za-z0-9_-]{11})"),
    re.compile(r"youtu\.be/([A-Za-z0-9_-]{11})"),
    re.compile(r"youtube\.com/shorts/([A-Za-z0-9_-]{11})"),
    re.compile(r"youtube\.com/embed/([A-Za-z0-9_-]{11})"),
    re.compile(r"youtube\.com/live/([A-Za-z0-9_-]{11})"),
]


def extract_video_id(url: Optional[str]) -> Optional[str]:
    if not url:
        return None
    for pattern in YOUTUBE_VIDEO_ID_PATTERNS:
        m = pattern.search(url)
        if m:
            return m.group(1)
    return None


def parse_time(raw: Optional[str]) -> Optional[datetime]:
    if not raw:
        return None
    s = raw.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(s)
    except ValueError:
        return None


def normalize_title(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    for prefix in ("Watched ", "Searched for "):
        if raw.startswith(prefix):
            return raw[len(prefix):]
    return raw


def extract_channel(record: dict) -> Optional[str]:
    subs = record.get("subtitles") or []
    if isinstance(subs, list) and subs:
        first = subs[0]
        if isinstance(first, dict):
            name = first.get("name")
            if isinstance(name, str) and name.strip():
                return name.strip()
    return None


def is_youtube_record(record: dict) -> bool:
    if record.get("header") == "YouTube":
        return True
    products = record.get("products") or []
    if isinstance(products, list) and "YouTube" in products:
        return True
    return False


def is_search_record(record: dict) -> bool:
    title = record.get("title", "")
    return isinstance(title, str) and title.startswith("Searched for ")


def record_to_event(record: dict, source_file: str) -> Optional[WatchEvent]:
    if not isinstance(record, dict):
        return None
    if not is_youtube_record(record):
        return None
    if is_search_record(record):
        return None

    raw_title = record.get("title")
    url = record.get("titleUrl")
    raw_time = record.get("time")

    return WatchEvent(
        source_type="takeout",
        source_file=source_file,
        title=normalize_title(raw_title),
        channel=extract_channel(record),
        video_id=extract_video_id(url),
        url=url,
        watched_at=parse_time(raw_time),
        raw_time_text=raw_time,
        raw_json=json.dumps(record, ensure_ascii=False),
    )


def parse_takeout(json_text: str, source_file: str) -> list[WatchEvent]:
    data = json.loads(json_text)
    if not isinstance(data, list):
        raise ValueError("Expected top-level JSON array from Takeout watch-history.json")
    events: list[WatchEvent] = []
    for record in data:
        ev = record_to_event(record, source_file)
        if ev is not None:
            events.append(ev)
    return events


def _dedup_key(title: Optional[str], url: Optional[str], watched_at: Optional[datetime]) -> tuple:
    return (
        title or "",
        url or "",
        watched_at.isoformat() if watched_at else "",
    )


def dedup_events(
    new_events: Iterable[WatchEvent],
    existing_keys: set[tuple],
) -> tuple[list[WatchEvent], int]:
    """Return (kept, skipped). Dedup on (title, url, watched_at)."""
    kept: list[WatchEvent] = []
    skipped = 0
    seen_in_batch: set[tuple] = set()
    for ev in new_events:
        key = _dedup_key(ev.title, ev.url, ev.watched_at)
        if key in existing_keys or key in seen_in_batch:
            skipped += 1
            continue
        seen_in_batch.add(key)
        kept.append(ev)
    return kept, skipped


def import_summary(events: list[WatchEvent]) -> dict:
    n = len(events)
    timestamps = [e.watched_at for e in events if e.watched_at]
    return {
        "rows": n,
        "missing_title": sum(1 for e in events if not e.title),
        "missing_channel": sum(1 for e in events if not e.channel),
        "missing_url": sum(1 for e in events if not e.url),
        "earliest": min(timestamps).isoformat() if timestamps else None,
        "latest": max(timestamps).isoformat() if timestamps else None,
    }
