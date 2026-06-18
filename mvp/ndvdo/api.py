"""FastAPI gateway for the MVP scaffold.

Exposes a slice of the OpenAPI contract (docs/api/openapi.yaml):
  POST /v1/ingest/events     -> push a raw event into the pipeline
  GET  /v1/stories/{id}      -> fetch a Story Object
  GET  /v1/stories           -> list stories
  GET  /app/v1/feed/brief    -> finite consumer brief (published renders)
  GET  /healthz
"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException

from .models import RawEvent
from .pipeline import wire_pipeline
from .services import ingestion
from .store import store

app = FastAPI(title="NDVDO / 2 Min News MVP", version="0.1.0")


@app.on_event("startup")
async def _startup() -> None:
    wire_pipeline()


@app.get("/healthz")
async def healthz() -> dict:
    return {"status": "ok", "stories": len(store.all())}


@app.post("/v1/ingest/events", status_code=202)
async def ingest_event(event: RawEvent) -> dict:
    story = await ingestion.ingest(event)
    return {
        "story_id": story.story_id,
        "dedup_hash": story.dedup_hash,
        "status": story.status.value,
        "risk_tier": story.risk_tier.value,
        "renders": len(story.renders),
    }


@app.get("/v1/stories/{story_id}")
async def get_story(story_id: str) -> dict:
    story = store.get(story_id)
    if not story:
        raise HTTPException(status_code=404, detail="story not found")
    return story.model_dump(mode="json")


@app.get("/v1/stories")
async def list_stories() -> dict:
    return {"items": [s.model_dump(mode="json") for s in store.all()]}


@app.get("/app/v1/feed/brief")
async def feed_brief(language: str = "en") -> dict:
    cards = []
    for s in store.published():
        for r in s.renders:
            if r.language == language and r.state.value == "published":
                cards.append(
                    {
                        "story_id": s.story_id,
                        "render_id": r.render_id,
                        "headline": s.canonical.headline,
                        "category": s.canonical.category,
                        "language": r.language,
                        "video_url": r.video_url,
                        "subtitle_url": r.subtitle_url,
                        "duration_s": r.duration_s,
                        "is_breaking": s.risk_tier.value == "high",
                        "published_at": r.published_at.isoformat() if r.published_at else None,
                    }
                )
    # Finite brief: rank by importance, cap the list (it "ends").
    cards.sort(key=lambda c: c["is_breaking"], reverse=True)
    return {"total": len(cards), "items": cards[:10]}
