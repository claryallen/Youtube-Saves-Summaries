# CLAUDE.md

## Project
YouTube History Selector

## Goal
A local-first macOS app for importing YouTube watch history from Google Takeout, selecting videos worth deeper review, and generating detailed summary jobs plus exports for Claude, ChatGPT, Perplexity, and Obsidian.

## Phase one scope
Takeout-only.
Do not implement Chrome import, YouTube scraping, transcript fetching, or direct model API integration in phase one.

## Product truth
Google Takeout provides watch history metadata, not transcripts.
Phase one is therefore a:
- history import tool
- selection UI
- summary job manager
- prompt/export generator

Do not imply that quote-accurate summaries are guaranteed from Takeout alone.

## Stack
- Python 3.9+ (Mac mini ships 3.9.6 via CommandLineTools — works fine)
- FastAPI
- SQLite
- Jinja templates
- HTMX or minimal vanilla JS
- Local filesystem only

## Priorities
1. Reliability
2. Local privacy
3. Simple workflow
4. Strong prompt exports
5. Future-ready schema for transcript enrichment

## Data source
- Primary and only phase-one source: Google Takeout `watch-history.json`

## Data model guidance
Model watch events, not just unique videos.
The same video may be watched multiple times on different dates.

## Summary job guidance
Summary jobs must support:
- `url_only` in phase one
- `transcript_backed` reserved for phase two

Statuses should support:
- `queued`
- `exported`
- `completed`
- `needs_transcript`
- `archived`

## Prompt generation rules
Prompt packets must:
- ask for long-form summaries
- ask for takeaways and frameworks
- request direct quotes only when source support exists
- instruct the model not to invent quotes
- request paraphrased takeaways when quotes are not verifiable
- frame the output as **re-read / digestion** material for a personal knowledge base
- include action items only as an optional, de-emphasized section

## Export rules
Support:
- CSV
- JSON
- Obsidian markdown
- prompt packets
- combined markdown exports

## Privacy rules
- Keep everything local by default
- No analytics
- No secrets needed
- No automatic uploads

## UI rules
- Optimize for large history lists
- Default sort by watched_at descending
- Easy multi-select and bulk actions
- Clear import/export feedback
- Good empty/error states

## Code rules
- Use small readable modules
- Prefer explicit typing
- Add tests for parser and exports
- Avoid overengineering
- Keep dependencies minimal

## Delivery workflow
1. Plan briefly
2. Build MVP in small steps
3. Test key parsing/export paths
4. Document setup and run instructions in README

## Run
```bash
cd ~/local-ai/youtube-history-selector
./run.sh
```
Default port: 8765 (avoids the daily-dashboard's port 8000).

## Tests
```bash
.venv/bin/pytest -q
```
