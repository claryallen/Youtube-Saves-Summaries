import csv
import io
import json
from pathlib import Path
from typing import Iterable, Optional

from app.models import SummaryJob, WatchEvent
from app.prompts import build_prompt_packet

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)


def _safe_filename(s: str, max_len: int = 80) -> str:
    keep: list[str] = []
    for ch in s:
        if ch.isalnum() or ch in "-_ ":
            keep.append(ch)
        else:
            keep.append("_")
    out = "".join(keep).strip().replace(" ", "_")
    return (out or "untitled")[:max_len]


def events_to_csv(events: Iterable[WatchEvent]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "id", "title", "channel", "video_id", "url",
        "watched_at", "summary_status", "tags", "source_type",
    ])
    for e in events:
        writer.writerow([
            e.id,
            e.title or "",
            e.channel or "",
            e.video_id or "",
            e.url or "",
            e.watched_at.isoformat() if e.watched_at else "",
            e.summary_status or "",
            e.tags or "",
            e.source_type or "",
        ])
    return buf.getvalue()


def events_to_json(events: Iterable[WatchEvent]) -> str:
    payload = []
    for e in events:
        payload.append({
            "id": e.id,
            "title": e.title,
            "channel": e.channel,
            "video_id": e.video_id,
            "url": e.url,
            "watched_at": e.watched_at.isoformat() if e.watched_at else None,
            "summary_status": e.summary_status,
            "tags": e.tags,
            "source_type": e.source_type,
        })
    return json.dumps(payload, indent=2, ensure_ascii=False)


def _yaml_safe(s: str) -> str:
    # Replace double-quotes with single, strip newlines.
    return s.replace('"', "'").replace("\n", " ").strip()


def event_to_obsidian_markdown(
    event: WatchEvent,
    job: Optional[SummaryJob] = None,
    summary_body: Optional[str] = None,
) -> str:
    title = event.title or "(untitled video)"
    channel = event.channel or ""
    url = event.url or ""
    video_id = event.video_id or ""
    watched = event.watched_at.isoformat() if event.watched_at else ""
    tags = event.tags or ""
    summary_type = job.summary_type if job else "url_only"
    summary_status = (job.summary_status if job else event.summary_status) or "none"

    frontmatter = "\n".join([
        "---",
        f'title: "{_yaml_safe(title)}"',
        f'channel: "{_yaml_safe(channel)}"',
        f"watched_at: {watched}",
        f"url: {url}",
        f"video_id: {video_id}",
        f"source_type: {event.source_type or ''}",
        f"summary_type: {summary_type}",
        f"summary_status: {summary_status}",
        f"tags: [{tags}]",
        "---",
        "",
    ])

    body = summary_body or "_No summary yet — paste the model's reply here._"
    notes = event.user_notes or ""

    sections = "\n".join([
        "# Summary",
        body,
        "",
        "# Key Takeaways",
        "",
        "# Quotes",
        "",
        "# Frameworks",
        "",
        "# Action Items",
        "",
        "# Notes",
        notes,
        "",
        "# Metadata",
        f"- Imported from: {event.source_file or 'unknown'}",
        f"- Event ID: {event.id}",
        "",
    ])

    return frontmatter + sections


def write_prompt_packet_file(event: WatchEvent, job: SummaryJob) -> Path:
    fname = f"prompt_{event.id}_{_safe_filename(event.title or 'video')}.md"
    path = OUTPUT_DIR / fname
    body = job.prompt_text or build_prompt_packet(event, job)
    path.write_text(body, encoding="utf-8")
    return path


def write_obsidian_markdown_file(
    event: WatchEvent,
    job: Optional[SummaryJob] = None,
    summary_body: Optional[str] = None,
) -> Path:
    fname = f"video_{event.id}_{_safe_filename(event.title or 'video')}.md"
    path = OUTPUT_DIR / fname
    path.write_text(event_to_obsidian_markdown(event, job, summary_body), encoding="utf-8")
    return path


def combined_markdown(
    pairs: list[tuple[WatchEvent, Optional[SummaryJob]]],
) -> str:
    chunks: list[str] = []
    for event, job in pairs:
        chunks.append(event_to_obsidian_markdown(event, job))
        chunks.append("\n---\n")
    return "\n".join(chunks)
