from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.utcnow()


class WatchEvent(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    source_type: str = Field(default="takeout")
    source_file: Optional[str] = None
    title: Optional[str] = None
    channel: Optional[str] = None
    video_id: Optional[str] = Field(default=None, index=True)
    url: Optional[str] = None
    watched_at: Optional[datetime] = Field(default=None, index=True)
    raw_time_text: Optional[str] = None
    selected_for_summary: bool = Field(default=False)
    summary_status: str = Field(default="none")
    tags: Optional[str] = None
    user_notes: Optional[str] = None
    raw_json: Optional[str] = None
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)


class SummaryJob(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    watch_event_id: int = Field(foreign_key="watchevent.id", index=True)
    summary_type: str = Field(default="url_only")
    summary_status: str = Field(default="queued")
    target_models: Optional[str] = Field(default="claude,chatgpt,perplexity,notebooklm")
    prompt_text: Optional[str] = None
    transcript_status: Optional[str] = None
    transcript_text: Optional[str] = None
    summary_text: Optional[str] = None
    output_markdown_path: Optional[str] = None
    output_json_path: Optional[str] = None
    user_notes: Optional[str] = None
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)
