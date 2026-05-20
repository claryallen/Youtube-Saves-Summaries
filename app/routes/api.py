from datetime import datetime
from typing import Optional

import json as _json

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from pydantic import BaseModel, ValidationError
from sqlmodel import Session

from app.auth import require_bearer_token
from app.db import get_engine, get_session
from app.models import SummaryJob, WatchEvent
from app.parser import extract_video_id
from app.prompts import build_prompt_packet
from app.youtube import fetch_youtube_title, is_youtube_url


def _run_summarize_background(job_id: int):
    """Run in background thread — creates its own DB session."""
    from app.summarizer import generate_summary
    from sqlmodel import Session as S
    try:
        with S(get_engine()) as s:
            generate_summary(job_id, s)
    except Exception as exc:
        from sqlmodel import Session as S2
        from datetime import datetime as dt
        with S2(get_engine()) as s2:
            j = s2.get(SummaryJob, job_id)
            if j:
                j.summary_status = "error"
                j.summary_text = f"_Auto-summarize error: {exc}_"
                j.updated_at = dt.utcnow()
                s2.add(j)
                s2.commit()


class WatchEventIn(BaseModel):
    url: str
    title: Optional[str] = None
    channel: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[str] = None
    create_job: bool = True


router = APIRouter(prefix="/api", dependencies=[Depends(require_bearer_token)])
diag_router = APIRouter(prefix="/api")


@diag_router.api_route("/ping", methods=["GET", "POST", "PUT", "OPTIONS"])
async def ping(request: Request):
    body = await request.body()
    import sys
    sys.stderr.write(
        f"[ping] method={request.method} "
        f"headers={dict(request.headers)} "
        f"body={body[:500]!r}\n"
    )
    sys.stderr.flush()
    return {"ok": True, "method": request.method, "body_len": len(body)}


async def _parse_payload(request: Request) -> WatchEventIn:
    """Accept JSON, form-urlencoded, or multipart form bodies."""
    ctype = (request.headers.get("content-type") or "").lower()
    if ctype.startswith("application/json"):
        data = _json.loads((await request.body()).decode("utf-8") or "{}")
    elif ctype.startswith("application/x-www-form-urlencoded") or ctype.startswith("multipart/form-data"):
        form = await request.form()
        data = {k: v for k, v in form.items() if isinstance(v, str)}
        if isinstance(data.get("create_job"), str):
            data["create_job"] = data["create_job"].lower() not in ("false", "0", "no", "")
    else:
        # Last resort: try JSON first, fall back to raw bytes ignored
        try:
            data = _json.loads((await request.body()).decode("utf-8") or "{}")
        except Exception:
            data = {}
    try:
        return WatchEventIn(**data)
    except ValidationError as exc:
        from fastapi import HTTPException, status as st
        raise HTTPException(status_code=st.HTTP_422_UNPROCESSABLE_ENTITY, detail=exc.errors())


@router.api_route("/watch-event", methods=["GET", "POST"])
async def create_watch_event(
    request: Request,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
):
    if request.method == "GET":
        qp = dict(request.query_params)
        if isinstance(qp.get("create_job"), str):
            qp["create_job"] = qp["create_job"].lower() not in ("false", "0", "no", "")
        from pydantic import ValidationError as _VE
        from fastapi import HTTPException as _HE, status as _st
        try:
            payload = WatchEventIn(**qp)
        except _VE as exc:
            raise _HE(status_code=_st.HTTP_422_UNPROCESSABLE_ENTITY, detail=exc.errors())
    else:
        payload = await _parse_payload(request)

    title = payload.title
    if not title and is_youtube_url(payload.url):
        title = await fetch_youtube_title(payload.url)

    now = datetime.utcnow()
    event = WatchEvent(
        source_type="iphone_share",
        source_file="ios_shortcut",
        title=title,
        channel=payload.channel,
        video_id=extract_video_id(payload.url),
        url=payload.url,
        watched_at=now,
        raw_time_text=now.isoformat(),
        user_notes=payload.notes,
        tags=payload.tags,
        selected_for_summary=payload.create_job,
        summary_status="queued" if payload.create_job else "none",
    )
    session.add(event)
    session.commit()
    session.refresh(event)

    job_id: Optional[int] = None
    if payload.create_job:
        job = SummaryJob(
            watch_event_id=event.id,
            summary_type="url_only",
            summary_status="queued",
            target_models="claude,chatgpt,perplexity,notebooklm",
            user_notes=payload.notes,
        )
        job.prompt_text = build_prompt_packet(event, job)
        session.add(job)
        session.commit()
        session.refresh(job)
        job_id = job.id

        # Auto-summarize in background — fetch transcript + generate Claude summary
        background_tasks.add_task(_run_summarize_background, job_id)

    return {
        "ok": True,
        "watch_event_id": event.id,
        "fetched_title": title if title and not payload.title else None,
        "summary_job_id": job_id,
        "video_id": event.video_id,
        "title": event.title,
    }
