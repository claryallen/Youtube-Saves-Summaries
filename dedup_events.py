"""Remove duplicate WatchEvent rows (same video_id).

Keep strategy per group:
  1. The event with a SummaryJob that has transcript_status starting with 'ready'
     AND summary_text — i.e. a real transcript-backed summary.
  2. If multiple qualify, keep the one whose SummaryJob has the highest ID.
  3. If none qualify, keep the WatchEvent with the highest ID.

Deletes orphaned SummaryJobs before deleting the duplicate WatchEvents.
"""
import sqlite3
from pathlib import Path

DB = Path(__file__).parent / "data" / "youtube_history.db"


def main():
    con = sqlite3.connect(DB)
    cur = con.cursor()

    # --- Find all video_ids with duplicates ---
    cur.execute("""
        SELECT video_id, COUNT(*) AS cnt, GROUP_CONCAT(id) AS ids
        FROM watchevent
        WHERE video_id IS NOT NULL
        GROUP BY video_id
        HAVING cnt > 1
    """)
    groups = cur.fetchall()
    print(f"Found {len(groups)} duplicate video groups")

    to_delete_events = []

    for video_id, cnt, ids_str in groups:
        event_ids = [int(x) for x in ids_str.split(",")]

        # For each event_id, check if it has a good summary job
        cur.execute("""
            SELECT watch_event_id, id AS job_id
            FROM summaryjob
            WHERE watch_event_id IN ({})
              AND transcript_status LIKE 'ready%'
              AND summary_text IS NOT NULL
            ORDER BY id DESC
        """.format(",".join("?" * len(event_ids))), event_ids)
        good_jobs = cur.fetchall()

        if good_jobs:
            # Keep the event that has the best (highest job_id) completed summary
            keep_event_id = good_jobs[0][0]
        else:
            # Keep the most recently inserted event
            keep_event_id = max(event_ids)

        discard = [eid for eid in event_ids if eid != keep_event_id]
        to_delete_events.extend(discard)
        print(f"  video_id={video_id}: keep event {keep_event_id}, discard {discard}")

    if not to_delete_events:
        print("Nothing to delete.")
        con.close()
        return

    print(f"\nDeleting {len(to_delete_events)} duplicate WatchEvents (and their SummaryJobs)...")

    # Delete SummaryJobs first (no CASCADE configured)
    cur.execute(
        "DELETE FROM summaryjob WHERE watch_event_id IN ({})".format(
            ",".join("?" * len(to_delete_events))
        ),
        to_delete_events,
    )
    print(f"  Deleted {cur.rowcount} SummaryJob rows")

    # Delete WatchEvents
    cur.execute(
        "DELETE FROM watchevent WHERE id IN ({})".format(
            ",".join("?" * len(to_delete_events))
        ),
        to_delete_events,
    )
    print(f"  Deleted {cur.rowcount} WatchEvent rows")

    con.commit()
    con.close()
    print("Done.")


if __name__ == "__main__":
    main()
