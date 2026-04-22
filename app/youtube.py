"""Server-side YouTube helpers.

Runs in the app's network context where YouTube doesn't block requests
the way it blocks iOS Shortcuts' generic User-Agent. Used to backfill
titles for events captured via the iPhone Share Sheet (URL-only).
"""

import html as _html
import re
from typing import Optional

import httpx

_OG_TITLE = re.compile(
    r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']',
    re.IGNORECASE,
)
_TITLE_TAG = re.compile(r"<title>(.*?)</title>", re.IGNORECASE | re.DOTALL)

_BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def is_youtube_url(url: Optional[str]) -> bool:
    if not url:
        return False
    return ("youtube.com" in url) or ("youtu.be" in url)


def extract_title_from_html(html_text: Optional[str]) -> Optional[str]:
    """Pull the video title from YouTube watch-page HTML. Pure function."""
    if not html_text:
        return None
    m = _OG_TITLE.search(html_text)
    if m:
        title = _html.unescape(m.group(1)).strip()
        if title:
            return title
    m = _TITLE_TAG.search(html_text)
    if m:
        title = _html.unescape(m.group(1)).strip()
        if title.endswith(" - YouTube"):
            title = title[: -len(" - YouTube")].strip()
        if title:
            return title
    return None


async def fetch_youtube_title(url: str, timeout: float = 5.0) -> Optional[str]:
    """Fetch a YouTube URL and return the video title, or None on any failure."""
    if not is_youtube_url(url):
        return None
    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            r = await client.get(url, headers=_BROWSER_HEADERS)
            if r.status_code != 200:
                return None
            return extract_title_from_html(r.text)
    except Exception:
        return None


def fetch_youtube_title_sync(url: str, timeout: float = 5.0) -> Optional[str]:
    """Synchronous variant — for one-shot backfill scripts and tests."""
    if not is_youtube_url(url):
        return None
    try:
        r = httpx.get(
            url, headers=_BROWSER_HEADERS, timeout=timeout, follow_redirects=True
        )
        if r.status_code != 200:
            return None
        return extract_title_from_html(r.text)
    except Exception:
        return None
