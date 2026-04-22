from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select

from app.db import get_session
from app.models import SummaryJob, WatchEvent
from app.prompts import build_prompt_packet

BASE_DIR = Path(__file__).resolve().parent.parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

router = APIRouter()


@router.get("/jobs", response_class=HTMLResponse)
def jobs_page(
    request: Request,
    session: Session = Depends(get_session),
    status: Optional[str] = None,
):
    stmt = select(SummaryJob, WatchEvent).join(
        WatchEvent, SummaryJob.watch_event_id == WatchEvent.id
    )
    if status:
        stmt = stmt.where(SummaryJob.summary_status == status)
    stmt = stmt.order_by(SummaryJob.created_at.desc())
    rows = session.exec(stmt).all()
    return templates.TemplateResponse(
        "jobs.html",
        {"request": request, "rows": rows, "status": status or ""},
    )


@router.get("/jobs/{job_id}", response_class=HTMLResponse)
def job_detail(
    job_id: int,
    request: Request,
    session: Session = Depends(get_session),
):
    job = session.get(SummaryJob, job_id)
    if job is None:
        return RedirectResponse("/jobs", status_code=303)
    event = session.get(WatchEvent, job.watch_event_id)
    return templates.TemplateResponse(
        "job_detail.html",
        {"request": request, "job": job, "event": event},
    )


@router.post("/jobs/{job_id}")
def job_update(
    job_id: int,
    session: Session = Depends(get_session),
    user_notes: str = Form(default=""),
    summary_status: str = Form(default="queued"),
    regenerate_prompt: Optional[str] = Form(default=None),
):
    job = session.get(SummaryJob, job_id)
    if job is None:
        return RedirectResponse("/jobs", status_code=303)
    job.user_notes = user_notes
    job.summary_status = summary_status
    if regenerate_prompt:
        event = session.get(WatchEvent, job.watch_event_id)
        if event is not None:
            job.prompt_text = build_prompt_packet(event, job)
    job.updated_at = datetime.utcnow()
    session.add(job)
    session.commit()
    return RedirectResponse(f"/jobs/{job_id}", status_code=303)
