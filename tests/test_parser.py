import json

import pytest

from app.parser import parse_takeout

SAMPLE = [
    {
        "header": "YouTube",
        "title": "Watched Some Cool Talk",
        "titleUrl": "https://www.youtube.com/watch?v=ABCDEFGHIJK",
        "subtitles": [
            {"name": "Cool Channel", "url": "https://www.youtube.com/c/cool"}
        ],
        "time": "2024-01-15T08:30:00.000Z",
        "products": ["YouTube"],
    },
    {
        "header": "YouTube",
        "title": "Searched for python tutorials",
        "time": "2024-01-15T08:31:00.000Z",
        "products": ["YouTube"],
    },
    {
        "header": "YouTube",
        "title": "Watched a deleted video",
        "time": "2024-01-16T10:00:00.000Z",
        "products": ["YouTube"],
    },
    {
        "header": "Search",
        "title": "Some non-YouTube row",
        "time": "2024-01-16T10:05:00.000Z",
        "products": ["Search"],
    },
]


def test_parser_skips_searches_and_non_youtube_rows():
    events = parse_takeout(json.dumps(SAMPLE), source_file="t.json")
    titles = [e.title for e in events]
    assert "Some Cool Talk" in titles
    assert "a deleted video" in titles
    assert all(not (t or "").startswith("Searched for") for t in titles)
    assert "Some non-YouTube row" not in titles


def test_parser_extracts_channel_video_id_and_time():
    events = parse_takeout(json.dumps(SAMPLE), source_file="t.json")
    e = next(e for e in events if e.title == "Some Cool Talk")
    assert e.channel == "Cool Channel"
    assert e.video_id == "ABCDEFGHIJK"
    assert e.url == "https://www.youtube.com/watch?v=ABCDEFGHIJK"
    assert e.watched_at is not None
    assert e.watched_at.year == 2024
    assert e.source_type == "takeout"
    assert e.source_file == "t.json"
    assert e.raw_json is not None


def test_parser_handles_missing_url_and_channel():
    events = parse_takeout(json.dumps(SAMPLE), source_file="t.json")
    e = next(e for e in events if e.title == "a deleted video")
    assert e.url is None
    assert e.channel is None
    assert e.video_id is None


def test_parser_invalid_top_level_raises():
    with pytest.raises(ValueError):
        parse_takeout("{}", source_file="t.json")


def test_parser_handles_empty_array():
    events = parse_takeout("[]", source_file="t.json")
    assert events == []
