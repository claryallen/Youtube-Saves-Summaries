"""Shared Jinja2Templates instance with custom filters."""
from pathlib import Path

import markdown as _md
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def _markdown_filter(text: str) -> str:
    return _md.markdown(text or "", extensions=["nl2br", "fenced_code"])


templates.env.filters["markdown"] = _markdown_filter
