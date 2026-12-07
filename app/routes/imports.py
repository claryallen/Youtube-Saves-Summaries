from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select

from app.db import get_session
from app.models import WatchEvent
from app.parser import dedup_events, import_summary, parse_takeout

BASE_DIR = Path(__file__).resolve().parent.parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

router = APIRouter()


@router.get("/import", response_class=HTMLResponse)
def import_page(request: Request):
    return templates.TemplateResponse(
        "import.html", {"request": request, "result": None, "error": None}
    )


@router.post("/import", response_class=HTMLResponse)
async def import_upload(
    request: Request,
    file: UploadFile = File(...),
    since_date: Optional[str] = Form(None),
    session: Session = Depends(get_session),
):
    raw_bytes = await file.read()
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        text = raw_bytes.decode("utf-8", errors="replace")

    try:
        events = parse_takeout(text, source_file=file.filename or "watch-history.json")
    except ValueError as exc:
        return templates.TemplateResponse(
            "import.html",
            {"request": request, "result": None, "error": str(exc)},
        )

    # Filter by since_date if provided
    since_dt: Optional[datetime] = None
    if since_date and since_date.strip():
        try:
            since_dt = datetime.fromisoformat(since_date.strip()).replace(tzinfo=timezone.utc)
            events = [
                ev for ev in events
                if ev.watched_at and ev.watched_at.replace(tzinfo=timezone.utc) >= since_dt
            ]
        except ValueError:
            pass  # ignore bad date input, import all

    existing_keys: set[tuple] = set()
    rows = session.exec(
        select(WatchEvent.title, WatchEvent.url, WatchEvent.watched_at)
    ).all()
    for title, url, watched_at in rows:
        existing_keys.add((
            title or "",
            url or "",
            watched_at.isoformat() if watched_at else "",
        ))

    kept, skipped = dedup_events(events, existing_keys)
    for ev in kept:
        session.add(ev)
    session.commit()

    summary = import_summary(events)
    summary["imported"] = len(kept)
    summary["duplicates_skipped"] = skipped
    summary["filename"] = file.filename
    summary["since_date"] = since_date or "all"

    return templates.TemplateResponse(
        "import.html", {"request": request, "result": summary, "error": None}
    )
