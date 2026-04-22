from datetime import datetime

from app.models import WatchEvent
from app.parser import dedup_events


def make(title, url, ts):
    return WatchEvent(
        title=title,
        url=url,
        watched_at=datetime.fromisoformat(ts),
        source_type="takeout",
    )


def test_dedup_against_existing_keys():
    e1 = make("A", "https://y/u?v=1", "2024-01-01T00:00:00")
    e2 = make("B", "https://y/u?v=2", "2024-01-02T00:00:00")
    existing = {("A", "https://y/u?v=1", "2024-01-01T00:00:00")}
    kept, skipped = dedup_events([e1, e2], existing)
    assert skipped == 1
    assert len(kept) == 1
    assert kept[0].title == "B"


def test_dedup_within_same_batch():
    e1 = make("A", "https://y/u?v=1", "2024-01-01T00:00:00")
    e2 = make("A", "https://y/u?v=1", "2024-01-01T00:00:00")
    kept, skipped = dedup_events([e1, e2], set())
    assert skipped == 1
    assert len(kept) == 1


def test_same_video_at_different_times_kept():
    e1 = make("A", "https://y/u?v=1", "2024-01-01T00:00:00")
    e2 = make("A", "https://y/u?v=1", "2024-01-02T00:00:00")
    kept, skipped = dedup_events([e1, e2], set())
    assert skipped == 0
    assert len(kept) == 2


def test_different_videos_kept():
    e1 = make("A", "https://y/u?v=1", "2024-01-01T00:00:00")
    e2 = make("B", "https://y/u?v=2", "2024-01-01T00:00:00")
    kept, skipped = dedup_events([e1, e2], set())
    assert skipped == 0
    assert len(kept) == 2
