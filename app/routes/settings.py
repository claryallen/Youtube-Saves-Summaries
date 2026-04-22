from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select

from app.auth import get_or_create_token
from app.db import DB_PATH, get_session
from app.models import SummaryJob, WatchEvent

BASE_DIR = Path(__file__).resolve().parent.parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

router = APIRouter()


@router.get("/settings", response_class=HTMLResponse)
def settings_page(
    request: Request,
    session: Session = Depends(get_session),
):
    n_events = len(session.exec(select(WatchEvent.id)).all())
    n_jobs = len(session.exec(select(SummaryJob.id)).all())
    return templates.TemplateResponse(
        "settings.html",
        {
            "request": request,
            "n_events": n_events,
            "n_jobs": n_jobs,
            "db_path": str(DB_PATH),
            "api_token": get_or_create_token(),
        },
    )
