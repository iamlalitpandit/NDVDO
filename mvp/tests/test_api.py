"""API tests via FastAPI TestClient — exercises the OpenAPI surface end-to-end."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from ndvdo.analytics import analytics
from ndvdo.api import app
from ndvdo.services import editorial
from ndvdo.store import store


@pytest.fixture(autouse=True)
def _reset():
    store._by_id.clear()
    store._by_dedup.clear()
    editorial.review_queue.clear()
    analytics._events.clear()
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def _ingest(client, title, body, sid="s1", conf=0.85):
    return client.post(
        "/v1/ingest/events",
        json={
            "source": {"source_id": sid, "name": "Test", "type": "newswire", "confidence_score": conf},
            "title": title,
            "body": body,
        },
    )


def test_health(client):
    assert client.get("/healthz").json()["status"] == "ok"


def test_ingest_low_risk_publishes_and_appears_in_brief(client):
    r = _ingest(client, "New Library Opens Downtown",
                "A new public library opened downtown today with extended hours.")
    assert r.status_code == 202
    sid = r.json()["story_id"]

    story = client.get(f"/v1/stories/{sid}").json()
    assert story["status"] == "published"
    assert len(story["renders"]) == 4

    brief = client.get("/app/v1/feed/brief?language=en").json()
    assert brief["total"] >= 1
    assert any(c["story_id"] == sid for c in brief["items"])


def test_breaking_shows_verification_status(client):
    _ingest(client, "Court Verdict on Election Petition Announced",
            "The court delivered its verdict on the disputed election petition today.")
    breaking = client.get("/app/v1/breaking").json()
    assert len(breaking) >= 1
    assert breaking[0]["verification_status"] in {"developing", "partially_verified", "verified"}


def test_correction_flags_and_reissues_renders(client):
    sid = _ingest(client, "Bridge Project Cost Reported",
                  "Officials reported the bridge project cost was 50 crore rupees.").json()["story_id"]
    story = client.get(f"/v1/stories/{sid}").json()
    claim_id = story["claims"][0]["claim_id"]

    resp = client.post(
        f"/v1/stories/{sid}/corrections",
        json={"claim_id": claim_id, "new": "The cost was 75 crore rupees.",
              "reason": "Initial figure was wrong", "by": "editor-1"},
    )
    assert resp.status_code == 202
    story = client.get(f"/v1/stories/{sid}").json()
    assert len(story["corrections"]) == 1
    # Re-render via pipeline produced fresh published renders again.
    assert any(r["state"] == "published" for r in story["renders"])


def test_engagement_events_feed_analytics_completion_rate(client):
    sid = _ingest(client, "City Marathon Draws Record Crowd",
                  "The annual city marathon drew a record crowd this year.").json()["story_id"]
    story = client.get(f"/v1/stories/{sid}").json()
    rid = story["renders"][0]["render_id"]

    client.post("/app/v1/events", json=[
        {"event": "view_start", "render_id": rid, "story_id": sid, "language": "en", "ts": "2026-06-18T00:00:00Z"},
        {"event": "view_complete", "render_id": rid, "story_id": sid, "language": "en", "duration_s": 20,
         "ts": "2026-06-18T00:00:20Z"},
    ])
    a = client.get(f"/v1/analytics/stories/{sid}").json()
    render_stats = next(r for r in a["renders"] if r["render_id"] == rid)
    assert render_stats["completion_rate"] == 1.0


def test_on_demand_render_for_new_language(client):
    sid = _ingest(client, "Tech Park Inaugurated",
                  "A new technology park was inaugurated creating thousands of jobs.").json()["story_id"]
    resp = client.post(f"/v1/stories/{sid}/renders",
                       json={"targets": [{"language": "ta", "platform": "reels"}]})
    assert resp.status_code == 202
    langs = {r["language"] for r in resp.json()}
    assert "ta" in langs


def test_source_scoring_updates_confidence(client):
    _ingest(client, "Weather Update Issued", "The weather department issued a forecast update today.", sid="wx-1", conf=0.5)
    resp = client.post("/v1/sources/wx-1/score", json={"delta": 0.2, "reason": "accurate track record"})
    assert resp.json()["updated_refs"] >= 1
