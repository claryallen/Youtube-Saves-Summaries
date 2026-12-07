from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import or_
from sqlmodel import Session, select

from app.db import get_session
from app.models import SummaryJob, WatchEvent
from app.prompts import build_prompt_packet

BASE_DIR = Path(__file__).resolve().parent.parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

router = APIRouter()

PER_PAGE = 100


def _tag_counts(session: Session) -> list[tuple[str, int]]:
    """Return [(tag, count)] sorted by count desc for sidebar."""
    rows = session.exec(
        select(WatchEvent).where(WatchEvent.tags != None).where(WatchEvent.tags != "")
    ).all()
    counts: Counter = Counter()
    for ev in rows:
        for t in (ev.tags or "").split(","):
            t = t.strip()
            if t:
                counts[t] += 1
    return sorted(counts.items(), key=lambda x: -x[1])


@router.get("/library", response_class=HTMLResponse)
def library_page(
    request: Request,
    session: Session = Depends(get_session),
    q: Optional[str] = None,
    start: Optional[str] = None,
    end: Optional[str] = None,
    status: Optional[str] = None,
    tag: Optional[str] = None,
    page: int = 1,
):
    stmt = select(WatchEvent)

    if q:
        like = f"%{q}%"
        stmt = stmt.where(
            or_(
                WatchEvent.title.ilike(like),
                WatchEvent.channel.ilike(like),
                WatchEvent.url.ilike(like),
            )
        )
    if start:
        try:
            stmt = stmt.where(WatchEvent.watched_at >= datetime.fromisoformat(start))
        except ValueError:
            pass
    if end:
        try:
            stmt = stmt.where(WatchEvent.watched_at <= datetime.fromisoformat(end))
        except ValueError:
            pass
    if status:
        stmt = stmt.where(WatchEvent.summary_status == status)
    if tag:
        stmt = stmt.where(WatchEvent.tags.ilike(f"%{tag}%"))

    stmt = stmt.order_by(WatchEvent.watched_at.desc())
    all_rows = session.exec(stmt).all()
    total = len(all_rows)

    page = max(1, page)
    start_idx = (page - 1) * PER_PAGE
    rows = all_rows[start_idx : start_idx + PER_PAGE]
    pages = max(1, (total + PER_PAGE - 1) // PER_PAGE)

    # Map event_id → most recent summary_job_id + transcript_status
    job_map: dict[int, int] = {}
    transcript_map: dict[int, str] = {}  # event_id → transcript_status
    if rows:
        event_ids = [e.id for e in rows]
        job_rows = session.exec(
            select(SummaryJob.id, SummaryJob.watch_event_id, SummaryJob.transcript_status)
            .where(SummaryJob.watch_event_id.in_(event_ids))
            .order_by(SummaryJob.id.desc())
        ).all()
        for jid, eid, ts in job_rows:
            if eid not in job_map:
                job_map[eid] = jid
                transcript_map[eid] = ts or ""

    tag_counts = _tag_counts(session)

    return templates.TemplateResponse(
        "library.html",
        {
            "request": request,
            "rows": rows,
            "job_map": job_map,
            "transcript_map": transcript_map,
            "q": q or "",
            "start": start or "",
            "end": end or "",
            "status": status or "",
            "tag": tag or "",
            "tag_counts": tag_counts,
            "page": page,
            "pages": pages,
            "total": total,
        },
    )


@router.post("/library/bulk")
def library_bulk(
    session: Session = Depends(get_session),
    selected_ids: list[int] = Form(default=[]),
    action: str = Form(...),
    tags_value: str = Form(default=""),
):
    if not selected_ids:
        return RedirectResponse("/library", status_code=303)

    events = session.exec(
        select(WatchEvent).where(WatchEvent.id.in_(selected_ids))
    ).all()
    now = datetime.utcnow()

    if action == "create_jobs":
        for ev in events:
            job = SummaryJob(
                watch_event_id=ev.id,
                summary_type="url_only",
                summary_status="queued",
                target_models="claude,chatgpt,perplexity,notebooklm",
            )
            job.prompt_text = build_prompt_packet(ev, job)
            session.add(job)
            ev.summary_status = "queued"
            ev.selected_for_summary = True
            ev.updated_at = now
        session.commit()
        return RedirectResponse("/jobs", status_code=303)

    if action == "add_tags":
        new_tags = [t.strip() for t in tags_value.split(",") if t.strip()]
        for ev in events:
            existing = [t.strip() for t in (ev.tags or "").split(",") if t.strip()]
            merged = sorted(set(existing + new_tags))
            ev.tags = ",".join(merged)
            ev.updated_at = now
        session.commit()
        return RedirectResponse("/library", status_code=303)

    if action == "archive":
        for ev in events:
            ev.summary_status = "archived"
            ev.updated_at = now
        session.commit()
        return RedirectResponse("/library", status_code=303)

    if action == "delete":
        for ev in events:
            session.delete(ev)
        session.commit()
        return RedirectResponse("/library", status_code=303)

    ids_qs = ",".join(str(i) for i in selected_ids)
    if action == "export_csv":
        return RedirectResponse(f"/exports/csv?ids={ids_qs}", status_code=303)
    if action == "export_json":
        return RedirectResponse(f"/exports/json?ids={ids_qs}", status_code=303)
    if action == "export_obsidian":
        return RedirectResponse(f"/exports/obsidian?ids={ids_qs}", status_code=303)

    return RedirectResponse("/library", status_code=303)
