"""Generate Claude-powered summaries from transcripts."""
from __future__ import annotations

import os
from datetime import datetime
from typing import Optional

from sqlmodel import Session

from app.models import SummaryJob, WatchEvent
from app.transcript import TranscriptUnavailable, fetch_transcript


def _get_api_key() -> str:
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        # Try loading from .env in project root
        env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
        try:
            with open(env_path) as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("ANTHROPIC_API_KEY="):
                        key = line.split("=", 1)[1].strip()
                        break
        except FileNotFoundError:
            pass
    if not key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY not set. Add it to your environment or .env file."
        )
    return key


def _build_transcript_prompt(event: WatchEvent, job: SummaryJob, transcript: str) -> str:
    title = event.title or "(unknown title)"
    channel = event.channel or "(unknown channel)"
    url = event.url or "(no URL)"
    watched_at = event.watched_at.isoformat() if event.watched_at else "(unknown)"
    tags = event.tags or "(none)"
    user_notes = job.user_notes or event.user_notes or "(none)"

    return f"""You are creating a knowledge-building summary of a YouTube video for long-term personal reference and re-read digestion. You have the full transcript below.

## Video metadata
- Title: {title}
- Channel: {channel}
- Watched: {watched_at}
- URL: {url}
- My notes: {user_notes}
- Tags: {tags}

## Full Transcript
{transcript}

---

## Task
Using the transcript above, create a detailed, high-quality summary optimized for re-reading and digesting ideas later. Output exactly these sections in this order:

### 1. Thesis
One sentence stating the core argument or main idea.

### 2. Long-form Summary
Several substantive paragraphs covering the actual content in depth. Capture the arc of the talk, not just bullet points.

### 3. Key Takeaways
The 5–10 most important ideas as a bulleted list.

### 4. Quotes
Pull 3–6 of the most memorable direct quotes verbatim from the transcript.

### 5. Frameworks and Mental Models
Named ways of thinking introduced or referenced — with brief explanation of each.

### 6. Tools / Concepts Mentioned
Vocabulary, tools, terms — with one-line definitions.

### 7. Action Items
Optional and de-emphasized. Include only if they naturally arise from the material. This is a re-read digestion document, not a task list.

### 8. Why It Matters
Why this is worth remembering. What changes after absorbing it.

### 9. Tags
Exactly 5 tags, lowercase, hyphen-separated, comma-delimited.

## Rules
- Quote verbatim from the transcript — you have the source material.
- Be specific and detailed throughout.
- Optimize for future retrieval in a personal knowledge base — depth over brevity.
"""


def generate_summary(job_id: int, session: Session) -> SummaryJob:
    """
    Full pipeline: fetch transcript → call Claude → store summary.
    Updates job in-place and commits. Returns the updated job.
    """
    job = session.get(SummaryJob, job_id)
    if job is None:
        raise ValueError(f"Job {job_id} not found")

    event = session.get(WatchEvent, job.watch_event_id)
    if event is None:
        raise ValueError(f"WatchEvent {job.watch_event_id} not found")

    now = datetime.utcnow()

    # ── Step 1: fetch transcript ──────────────────────────────────────────
    if not event.video_id:
        job.transcript_status = "unavailable"
        job.summary_text = "_No video ID — cannot fetch transcript._"
        job.summary_type = "url_only"
        # Finished: nothing to summarize. Without this the job stayed "queued" and was retried every run.
        job.summary_status = "completed"
        job.updated_at = now
        event.summary_status = "completed"
        session.add(job)
        session.add(event)
        session.commit()
        session.refresh(job)
        return job

    job.transcript_status = "fetching"
    job.updated_at = now
    session.add(job)
    session.commit()

    try:
        transcript_text, source = fetch_transcript(event.video_id)
        job.transcript_text = transcript_text
        job.transcript_status = f"ready:{source}"
        job.summary_type = "transcript_backed"
    except TranscriptUnavailable as e:
        job.transcript_status = f"unavailable:{e}"
        # Fall back to URL-only prompt via Claude (no transcript)
        transcript_text = None

    job.updated_at = now
    session.add(job)
    session.commit()

    # ── Step 2: call Claude ───────────────────────────────────────────────
    import anthropic  # lazy import so app starts even if not installed

    client = anthropic.Anthropic(api_key=_get_api_key())

    if transcript_text:
        prompt = _build_transcript_prompt(event, job, transcript_text)
        model_note = "transcript-backed"
    else:
        # No transcript — use the existing prompt packet with a note
        from app.prompts import build_prompt_packet
        prompt = build_prompt_packet(event, job)
        prompt += "\n\n_Note: transcript unavailable; summary based on title/metadata only._"
        model_note = "url-only fallback"

    message = client.messages.create(
        # Sonnet 4.5 was retired 2026-11-30. Sonnet 5.5 thinks first, so its reply
        # opens with a thinking block: read the text blocks, and leave room for both.
        model="claude-sonnet-5-5",
        max_tokens=16000,
        messages=[{"role": "user", "content": prompt}],
    )

    summary_md = "".join(b.text for b in message.content if b.type == "text").strip()
    if not summary_md:
        raise RuntimeError("no summary text in the reply (stop_reason=%s)" % message.stop_reason)

    # ── Step 3: store result ──────────────────────────────────────────────
    job.summary_text = summary_md
    job.summary_status = "completed"
    job.updated_at = datetime.utcnow()
    event.summary_status = "completed"
    event.updated_at = datetime.utcnow()
    session.add(job)
    session.add(event)
    session.commit()
    session.refresh(job)
    return job
