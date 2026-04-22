from datetime import datetime

from app.models import SummaryJob, WatchEvent
from app.prompts import build_prompt_packet


def test_prompt_includes_video_metadata():
    ev = WatchEvent(
        title="My Talk",
        channel="Some Channel",
        url="https://youtu.be/ABCDEFGHIJK",
        video_id="ABCDEFGHIJK",
        watched_at=datetime(2024, 1, 1, 8, 30),
        tags="python,ml",
    )
    job = SummaryJob(
        watch_event_id=1,
        summary_type="url_only",
        summary_status="queued",
        user_notes="Care about the framework section",
    )
    out = build_prompt_packet(ev, job)
    assert "My Talk" in out
    assert "Some Channel" in out
    assert "ABCDEFGHIJK" in out
    assert "python,ml" in out
    assert "Care about the framework section" in out


def test_prompt_has_quote_safety_rules():
    ev = WatchEvent(title="x", url="https://youtu.be/aaaaaaaaaaa")
    out = build_prompt_packet(ev)
    assert "do not invent quotes" in out.lower()
    assert "Direct quotes not verified from source material." in out
    assert "Paraphrased Takeaways" in out


def test_prompt_has_all_required_sections():
    ev = WatchEvent(title="x", url="https://youtu.be/aaaaaaaaaaa")
    out = build_prompt_packet(ev)
    for section in [
        "Thesis",
        "Long-form Summary",
        "Key Takeaways",
        "Quotes",
        "Frameworks and Mental Models",
        "Tools / Concepts Mentioned",
        "Action Items",
        "Why It Matters",
        "Tags",
    ]:
        assert section in out, f"missing section: {section}"


def test_prompt_frames_as_re_read_digestion():
    ev = WatchEvent(title="x", url="https://youtu.be/aaaaaaaaaaa")
    out = build_prompt_packet(ev)
    assert "re-read" in out.lower()
    assert "digest" in out.lower()
    assert "not a task list" in out.lower()


def test_prompt_works_without_job():
    ev = WatchEvent(title="x", url="https://youtu.be/aaaaaaaaaaa")
    out = build_prompt_packet(ev, None)
    assert "url_only" in out
