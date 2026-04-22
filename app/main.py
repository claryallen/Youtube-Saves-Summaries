from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.db import init_db
from app.routes import api as api_routes
from app.routes import exports_routes, imports, jobs, library, settings


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="YouTube History Selector", lifespan=lifespan)

BASE_DIR = Path(__file__).resolve().parent.parent
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

app.include_router(imports.router)
app.include_router(library.router)
app.include_router(jobs.router)
app.include_router(exports_routes.router)
app.include_router(settings.router)
app.include_router(api_routes.router)
app.include_router(api_routes.diag_router)


@app.get("/")
def index():
    return RedirectResponse(url="/library")
