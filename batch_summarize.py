"""Batch generate summaries for queued jobs.

Run from project root:
    .venv/bin/python batch_summarize.py

Processes one job at a time with a delay to avoid YouTube IP blocks.
Safe to re-run — skips already completed jobs.
Scheduled nightly via launchd; processes MAX_PER_RUN jobs newest-first.
"""
import time
from sqlmodel import Session, select

from app.db import get_engine
from app.models import SummaryJob, WatchEvent
from app.summarizer import generate_summary

MAX_PER_RUN = 10      # 10 per run, every 30 min = ~10 hours to clear backlog
DELAY_BETWEEN = 15    # seconds between transcript fetches


def process_job(job_id: int) -> tuple[int, str, str]:
    """Returns (job_id, status, message)."""
    try:
        with Session(get_engine()) as session:
            job = generate_summary(job_id, session)
            status = job.transcript_status or ""   # read while the session is open
        return job_id, "ok", status
    except Exception as e:
        return job_id, "error", str(e)


def main():
    engine = get_engine()
    with Session(engine) as session:
        # Join to WatchEvent so we can order by watched_at DESC (newest first)
        rows = session.exec(
            select(SummaryJob, WatchEvent)
            .join(WatchEvent, SummaryJob.watch_event_id == WatchEvent.id)
            .where(SummaryJob.summary_status.in_(["queued", "error"]))
            .order_by(WatchEvent.watched_at.desc())
            .limit(MAX_PER_RUN)
        ).all()
        job_ids = [job.id for job, _ in rows]
        total_queued = session.exec(
            select(SummaryJob)
            .where(SummaryJob.summary_status.in_(["queued", "error"]))
        ).all()
        remaining = len(total_queued)

    if not job_ids:
        print("Nothing to do — all jobs already summarized.")
        return

    print(f"Running {len(job_ids)} of {remaining} queued jobs (newest first, {DELAY_BETWEEN}s delay)\n")
    done = 0
    errors = 0
    start = time.time()

    for job_id in job_ids:
        jid, status, msg = process_job(job_id)
        done += 1
        elapsed = time.time() - start
        rate = done / elapsed if elapsed > 0 else 1
        eta = (len(job_ids) - done) / rate

        if status == "ok":
            src = msg.split(":")[0] if ":" in msg else msg
            print(f"[{done}/{len(job_ids)}] Job {jid} ✓  ({src})  ETA {int(eta//60)}m{int(eta%60)}s", flush=True)
        else:
            errors += 1
            print(f"[{done}/{len(job_ids)}] Job {jid} ✗  {msg[:80]}", flush=True)

        if done < len(job_ids):
            time.sleep(DELAY_BETWEEN)

    elapsed = time.time() - start
    left = remaining - len(job_ids) + errors
    print(f"\nDone in {int(elapsed//60)}m{int(elapsed%60)}s — {done-errors} succeeded, {errors} errors.")
    if left > 0:
        print(f"{left} jobs still queued — will continue in next run.")


if __name__ == "__main__":
    main()
