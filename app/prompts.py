from typing import Optional

from app.models import SummaryJob, WatchEvent


def build_prompt_packet(event: WatchEvent, job: Optional[SummaryJob] = None) -> str:
    """Build a prompt packet for re-read / digestion summaries.

    Action items are kept but de-emphasized — this is a knowledge-base
    digestion document, not a task list.
    """
    title = event.title or "(unknown title)"
    channel = event.channel or "(unknown channel)"
    url = event.url or "(no URL)"
    video_id = event.video_id or "(no video ID)"
    watched_at = event.watched_at.isoformat() if event.watched_at else "(unknown)"
    tags = event.tags or "(none)"
    user_notes = (job.user_notes if job else None) or event.user_notes or "(none)"
    summary_type = job.summary_type if job else "url_only"

    return f"""You are creating a knowledge-building summary of a YouTube video for long-term personal reference and re-read digestion.

## Video meta
- Title: {title}
- Channel: {channel}
- Watched at: {watched_at}
- URL: {url}
- Video ID: {video_id}
- User notes: {user_notes}
- Tags: {tags}
- Summary type: {summary_type}

## Task
Create a detailed, high-quality summary of this video, optimized for me to re-read and digest the ideas later.

Output exactly these sections, in this order, using these exact headings:

### 1. Thesis
One sentence stating the core argument or main idea.

### 2. Long-form Summary
Several substantive paragraphs covering the actual content. Depth over brevity.

### 3. Key Takeaways
The 5–10 most important ideas as a bulleted list.

### 4. Quotes
Notable direct quotes — see Rules below.

### 5. Frameworks and Mental Models
Named ways of thinking introduced or referenced.

### 6. Tools / Concepts Mentioned
Vocabulary, tools, terms — with one-line definitions.

### 7. Action Items
Optional and de-emphasized. Include only if they naturally arise from the material. This is a re-read digestion document, not a task list — do not pad this section.

### 8. Why It Matters
Why this is worth remembering. What changes after absorbing it.

### 9. Tags
Exactly 5 tags, lowercase, hyphen-separated, comma-delimited.

## Rules
- If you have access to transcript-level source material, include notable direct quotes verbatim.
- If you do NOT have transcript-level source material, do not invent quotes.
- In that case, the Quotes section must say exactly: "Direct quotes not verified from source material."
- Then add a subsection called "Paraphrased Takeaways" with the strongest specific points you can recall, clearly labeled as paraphrased.
- Be specific and detailed.
- Optimize for future retrieval in a personal knowledge base — depth over brevity.
"""
