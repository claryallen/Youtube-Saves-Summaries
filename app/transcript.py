"""Fetch YouTube transcripts via youtube-transcript-api."""
from __future__ import annotations


def fetch_transcript(video_id: str, max_chars: int = 80_000) -> tuple[str, str]:
    """
    Fetch transcript for a YouTube video.
    Returns (transcript_text, source) where source describes the transcript type.
    Raises TranscriptUnavailable if no transcript is available.
    """
    from youtube_transcript_api import YouTubeTranscriptApi
    from youtube_transcript_api._errors import NoTranscriptFound, TranscriptsDisabled

    ytt = YouTubeTranscriptApi()

    try:
        transcript_list = ytt.list(video_id)
    except TranscriptsDisabled:
        raise TranscriptUnavailable("Transcripts are disabled for this video.")
    except Exception as e:
        raise TranscriptUnavailable(f"Could not retrieve transcript list: {e}")

    # Prefer manual English, then auto-generated English, then translate
    transcript = None
    source = "unknown"
    try:
        transcript = transcript_list.find_manually_created_transcript(["en", "en-US", "en-GB"])
        source = "manual"
    except NoTranscriptFound:
        pass

    if transcript is None:
        try:
            transcript = transcript_list.find_generated_transcript(["en", "en-US", "en-GB"])
            source = "auto-generated"
        except NoTranscriptFound:
            pass

    if transcript is None:
        try:
            for t in transcript_list:
                transcript = t.translate("en") if t.language_code != "en" else t
                source = f"translated ({t.language_code})"
                break
        except Exception:
            pass

    if transcript is None:
        raise TranscriptUnavailable("No English transcript available for this video.")

    try:
        entries = transcript.fetch()
    except Exception as e:
        raise TranscriptUnavailable(f"Failed to fetch transcript data: {e}")

    # Each entry is a FetchedTranscriptSnippet with a .text attribute
    lines = []
    for entry in entries:
        if hasattr(entry, "text"):
            text = entry.text
        elif hasattr(entry, "get"):
            text = entry.get("text", "")
        else:
            text = str(entry)
        text = str(text).replace("\n", " ").strip()
        if text:
            lines.append(text)

    full_text = " ".join(lines)
    if len(full_text) > max_chars:
        full_text = full_text[:max_chars] + "\n\n[transcript truncated]"

    return full_text, source


class TranscriptUnavailable(Exception):
    pass
