from datetime import datetime
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from sqlmodel import Session, select

from app.db import get_session
from app.models import SummaryJob, WatchEvent
from app.prompts import build_prompt_packet
from app.templates import templates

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


@router.post("/jobs/{job_id}/summarize")
def job_summarize(
    job_id: int,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
):
    """Kick off transcript fetch + Claude summary in the background."""
    job = session.get(SummaryJob, job_id)
    if job is None:
        return JSONResponse({"error": "job not found"}, status_code=404)

    # Mark as in-progress immediately so UI can show spinner
    job.summary_status = "summarizing"
    job.updated_at = datetime.utcnow()
    session.add(job)
    session.commit()

    def _run():
        from app.db import get_engine
        from sqlmodel import Session as S
        with S(get_engine()) as s:
            from app.summarizer import generate_summary
            try:
                generate_summary(job_id, s)
            except Exception as exc:
                j = s.get(SummaryJob, job_id)
                if j:
                    j.summary_status = "error"
                    j.summary_text = f"_Error: {exc}_"
                    j.updated_at = datetime.utcnow()
                    s.add(j)
                    s.commit()

    background_tasks.add_task(_run)
    return JSONResponse({"ok": True, "status": "summarizing"})


@router.get("/jobs/{job_id}/status")
def job_status(job_id: int, session: Session = Depends(get_session)):
    """Poll endpoint for summary progress."""
    job = session.get(SummaryJob, job_id)
    if job is None:
        return JSONResponse({"error": "not found"}, status_code=404)
    return JSONResponse({
        "status": job.summary_status,
        "has_summary": bool(job.summary_text),
        "transcript_status": job.transcript_status or "",
    })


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
