from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select

from app.db import get_session
from app.exports import (
    OUTPUT_DIR,
    combined_markdown,
    events_to_csv,
    events_to_json,
    write_obsidian_markdown_file,
    write_prompt_packet_file,
)
from app.models import SummaryJob, WatchEvent

BASE_DIR = Path(__file__).resolve().parent.parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

router = APIRouter(prefix="/exports")


def _ids_from_qs(ids: Optional[str]) -> list[int]:
    if not ids:
        return []
    out: list[int] = []
    for piece in ids.split(","):
        piece = piece.strip()
        if piece.isdigit():
            out.append(int(piece))
    return out


@router.get("", response_class=HTMLResponse)
def exports_page(request: Request):
    return templates.TemplateResponse(
        "exports.html",
        {"request": request, "output_dir": str(OUTPUT_DIR)},
    )


@router.get("/csv")
def export_csv(
    session: Session = Depends(get_session),
    ids: Optional[str] = None,
):
    id_list = _ids_from_qs(ids)
    if id_list:
        events = session.exec(
            select(WatchEvent).where(WatchEvent.id.in_(id_list))
        ).all()
    else:
        events = session.exec(select(WatchEvent)).all()
    return Response(
        events_to_csv(events),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="watch_events.csv"'},
    )


@router.get("/json")
def export_json(
    session: Session = Depends(get_session),
    ids: Optional[str] = None,
):
    id_list = _ids_from_qs(ids)
    if id_list:
        events = session.exec(
            select(WatchEvent).where(WatchEvent.id.in_(id_list))
        ).all()
    else:
        events = session.exec(select(WatchEvent)).all()
    return Response(
        events_to_json(events),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="watch_events.json"'},
    )


@router.get("/obsidian", response_class=PlainTextResponse)
def export_obsidian(
    session: Session = Depends(get_session),
    ids: Optional[str] = None,
):
    id_list = _ids_from_qs(ids)
    if not id_list:
        return PlainTextResponse(
            "No IDs supplied. Use ?ids=1,2,3.", status_code=400
        )
    events = session.exec(
        select(WatchEvent).where(WatchEvent.id.in_(id_list))
    ).all()
    written: list[str] = []
    for ev in events:
        path = write_obsidian_markdown_file(ev)
        written.append(str(path))
    return PlainTextResponse(
        f"Wrote {len(written)} Obsidian notes to {OUTPUT_DIR}:\n\n"
        + "\n".join(written)
    )


@router.get("/prompt-packet/{job_id}", response_class=PlainTextResponse)
def export_prompt_packet(
    job_id: int, session: Session = Depends(get_session)
):
    job = session.get(SummaryJob, job_id)
    if job is None:
        return PlainTextResponse("Job not found.", status_code=404)
    event = session.get(WatchEvent, job.watch_event_id)
    if event is None:
        return PlainTextResponse("Event not found.", status_code=404)
    path = write_prompt_packet_file(event, job)
    if job.summary_status == "queued":
        job.summary_status = "exported"
    job.output_markdown_path = str(path)
    session.add(job)
    session.commit()
    return PlainTextResponse(
        f"Wrote prompt packet to:\n{path}\n\n"
        f"------------------------------- PROMPT -------------------------------\n\n"
        f"{job.prompt_text or ''}"
    )


@router.get("/combined-markdown")
def export_combined_markdown(
    session: Session = Depends(get_session),
    job_ids: Optional[str] = None,
):
    id_list = _ids_from_qs(job_ids)
    if not id_list:
        return PlainTextResponse(
            "No job IDs supplied. Use ?job_ids=1,2,3.", status_code=400
        )
    pairs = []
    for jid in id_list:
        job = session.get(SummaryJob, jid)
        if job is None:
            continue
        event = session.get(WatchEvent, job.watch_event_id)
        if event is None:
            continue
        pairs.append((event, job))
    return Response(
        combined_markdown(pairs),
        media_type="text/markdown",
        headers={
            "Content-Disposition": 'attachment; filename="combined_summaries.md"'
        },
    )
