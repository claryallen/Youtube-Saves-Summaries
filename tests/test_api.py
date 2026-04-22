import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine

from app.auth import get_or_create_token
from app.db import get_session
from app.main import app


@pytest.fixture
def client(tmp_path):
    test_engine = create_engine(
        f"sqlite:///{tmp_path}/test.db",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(test_engine)

    def override_get_session():
        with Session(test_engine) as s:
            yield s

    app.dependency_overrides[get_session] = override_get_session
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def test_api_requires_auth(client):
    r = client.post(
        "/api/watch-event",
        json={"url": "https://youtu.be/aaaaaaaaaaa"},
    )
    assert r.status_code == 401


def test_api_rejects_bad_token(client):
    r = client.post(
        "/api/watch-event",
        json={"url": "https://youtu.be/aaaaaaaaaaa"},
        headers={"Authorization": "Bearer wrong-token"},
    )
    assert r.status_code == 403


def test_api_creates_event_and_job(client):
    token = get_or_create_token()
    r = client.post(
        "/api/watch-event",
        json={
            "url": "https://www.youtube.com/watch?v=ABCDEFGHIJK",
            "title": "Test Video",
            "notes": "from iPhone",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["video_id"] == "ABCDEFGHIJK"
    assert body["title"] == "Test Video"
    assert body["watch_event_id"] is not None
    assert body["summary_job_id"] is not None


def test_api_skips_job_when_create_job_false(client):
    token = get_or_create_token()
    r = client.post(
        "/api/watch-event",
        json={
            "url": "https://www.youtube.com/watch?v=BBBBBBBBBBB",
            "title": "No-Job Video",
            "create_job": False,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["watch_event_id"] is not None
    assert body["summary_job_id"] is None
