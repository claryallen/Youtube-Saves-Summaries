# YouTube History Selector

Local-first macOS app for importing YouTube watch history from Google Takeout, browsing and selecting videos worth deeper review, and generating detailed summary jobs and exports for Claude / ChatGPT / Perplexity / NotebookLM / Obsidian.

**Phase one is Takeout-only.** No transcript fetching, no scraping, no LLM API calls, no auth.

## Setup

```bash
cd ~/local-ai/youtube-history-selector
./run.sh
```

The script creates `.venv` on first run, installs dependencies, and starts uvicorn on port **8765** with `--reload`.

Open http://localhost:8765 (or `http://<tailscale-ip>:8765` from another device on your tailnet).

## Get your watch history from Google Takeout

1. https://takeout.google.com
2. **Deselect all**, then select only **YouTube and YouTube Music**
3. "All YouTube data included" → keep only **history**
4. Format: **JSON**
5. Create export, download, unzip
6. Find `Takeout/YouTube and YouTube Music/history/watch-history.json`
7. Upload it on the **Import** page

## Workflow

1. **Import** — upload `watch-history.json`. Duplicates (same title + url + watched_at) are skipped automatically; the same video watched at different times is preserved.
2. **Library** — search, date-filter, status-filter, sort by watched_at desc. Multi-select rows with checkboxes.
3. **Bulk actions** from the library:
   - *Create summary jobs* — turns selected rows into queued jobs and generates prompt packets
   - *Add tags* — comma-separated, merged with existing
   - *Archive*
   - *Export CSV / JSON / Obsidian markdown*
4. **Summary Jobs** — open a job, edit notes, change status, regenerate the prompt with notes baked in, write the prompt packet to a file.
5. **Exports** — `output/` directory holds prompt packets and Obsidian markdown stubs.

## Prompt packets

Each prompt packet asks the model for a re-read / digestion summary:

1. Thesis · 2. Long-form Summary · 3. Key Takeaways · 4. Quotes · 5. Frameworks and Mental Models · 6. Tools / Concepts Mentioned · 7. Action Items (de-emphasized) · 8. Why It Matters · 9. Tags

Quote-safety rules are baked in: the model is told **not to invent quotes** and to substitute "Paraphrased Takeaways" when it has no transcript-level source access.

## Files written

- `data/youtube_history.db` — SQLite database (gitignored)
- `output/prompt_<id>_<title>.md` — written when you "view" a job's prompt packet
- `output/video_<id>_<title>.md` — written when you bulk-export Obsidian markdown

## Tests

```bash
.venv/bin/pytest -q
```

Covers parser, video_id extraction, dedup, prompt generation, CSV/JSON/Markdown exports.

## Running on the Mac mini, accessing from anywhere

Same pattern as `daily-dashboard`. Easiest: run `./run.sh` in a Terminal session (uvicorn auto-reloads on edits). For permanent always-on, copy the daily-dashboard launchd plist as a template, swap the path/port, and `launchctl load`.

## Schema

Two tables:
- `watchevent` — one row per watched video instance (the same video watched twice is two rows)
- `summaryjob` — one row per summary you want, linked to a `watchevent`

Phase-two columns are reserved but unused: `summaryjob.transcript_status`, `transcript_text`, `summary_type=transcript_backed`.

## Phase two (not built yet)

- Transcript fetching (`youtube-transcript-api` or similar)
- `summary_type=transcript_backed` jobs that include transcripts in the prompt
- Optional direct API calls to Claude / ChatGPT
- Chrome history import as an additional source

## Privacy

Everything stays local. No analytics, no API keys required, no automatic uploads. The SQLite DB and `output/` directory are both gitignored.
