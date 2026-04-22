from datetime import datetime

from app.exports import event_to_obsidian_markdown, events_to_csv, events_to_json
from app.models import SummaryJob, WatchEvent


def test_obsidian_markdown_has_frontmatter_and_sections():
    ev = WatchEvent(
        id=1,
        title="My Talk",
        channel="Some Channel",
        url="https://youtu.be/ABCDEFGHIJK",
        video_id="ABCDEFGHIJK",
        watched_at=datetime(2024, 1, 1, 8, 30),
        tags="python,ml",
        source_type="takeout",
        source_file="watch-history.json",
    )
    job = SummaryJob(
        id=10,
        watch_event_id=1,
        summary_type="url_only",
        summary_status="completed",
    )
    md = event_to_obsidian_markdown(ev, job, summary_body="The thesis is X.")
    assert md.startswith("---\n")
    assert 'title: "My Talk"' in md
    assert "video_id: ABCDEFGHIJK" in md
    assert "summary_type: url_only" in md
    assert "summary_status: completed" in md
    assert "tags: [python,ml]" in md
    assert "# Summary" in md
    assert "The thesis is X." in md
    for section in [
        "# Key Takeaways",
        "# Quotes",
        "# Frameworks",
        "# Action Items",
        "# Notes",
        "# Metadata",
    ]:
        assert section in md


def test_obsidian_markdown_handles_minimal_event():
    ev = WatchEvent(id=2)
    md = event_to_obsidian_markdown(ev)
    assert "---" in md
    assert "_No summary yet" in md
    assert "summary_type: url_only" in md


def test_obsidian_yaml_escapes_double_quotes_in_title():
    ev = WatchEvent(id=3, title='He said "hello" today')
    md = event_to_obsidian_markdown(ev)
    assert "He said 'hello' today" in md


def test_csv_has_header_and_rows():
    ev = WatchEvent(
        id=1, title="A", channel="C", video_id="vid",
        url="https://y/u?v=1",
        watched_at=datetime(2024, 1, 1),
    )
    out = events_to_csv([ev])
    lines = out.strip().splitlines()
    assert lines[0].startswith("id,title,channel")
    assert "A" in lines[1]
    assert "vid" in lines[1]


def test_json_export_is_valid():
    import json as _json

    ev = WatchEvent(
        id=1, title="A", channel="C", video_id="vid",
        url="https://y/u?v=1",
        watched_at=datetime(2024, 1, 1),
    )
    payload = _json.loads(events_to_json([ev]))
    assert isinstance(payload, list)
    assert payload[0]["title"] == "A"
    assert payload[0]["watched_at"].startswith("2024-01-01")
