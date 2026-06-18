"""Newsroom OS router — implements the /v1 surface of docs/api/openapi.yaml.

Request/response shapes mirror the OpenAPI components; generated reference models
live in ndvdo/generated/schemas.py (datamodel-codegen from the same spec). Each
endpoint is wired to the in-memory store + the event-bus pipeline.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from ..analytics import analytics
from ..models import Correction, RawEvent, RenderState
from ..services import editorial, ingestion
from ..services import render as render_svc
from ..store import store

router = APIRouter(prefix="/v1", tags=["newsroom"])


# --------------------------- ingestion ---------------------------
@router.post("/ingest/events", status_code=202)
async def ingest_event(event: RawEvent) -> dict:
    story = await ingestion.ingest(event)
    return {
        "ingest_id": event.ingest_id,
        "story_id": story.story_id,
        "dedup_hash": story.dedup_hash,
        "duplicate_of": story.story_id if len(story.sources) > 1 else None,
        "status": story.status.value,
        "risk_tier": story.risk_tier.value,
        "renders": len(story.renders),
    }


# --------------------------- stories ---------------------------
@router.get("/stories")
async def list_stories(
    status: Optional[str] = None,
    risk_tier: Optional[str] = None,
    category: Optional[str] = None,
    q: Optional[str] = None,
    limit: int = Query(20, le=100),
) -> dict:
    items = store.all()
    if status:
        items = [s for s in items if s.status.value == status]
    if risk_tier:
        items = [s for s in items if s.risk_tier.value == risk_tier]
    if category:
        items = [s for s in items if category in s.canonical.category]
    if q:
        ql = q.lower()
        items = [s for s in items if ql in s.canonical.headline.lower() or ql in s.canonical.summary.lower()]
    return {"items": [s.model_dump(mode="json") for s in items[:limit]], "next_cursor": None}


@router.get("/stories/{story_id}")
async def get_story(story_id: str) -> dict:
    story = store.get(story_id)
    if not story:
        raise HTTPException(404, "story not found")
    return story.model_dump(mode="json")


class StoryPatch(BaseModel):
    headline: Optional[str] = None
    summary: Optional[str] = None
    risk_tier: Optional[str] = None
    expected_updated_at: Optional[datetime] = None


@router.patch("/stories/{story_id}")
async def patch_story(story_id: str, patch: StoryPatch) -> dict:
    story = store.get(story_id)
    if not story:
        raise HTTPException(404, "story not found")
    # Optimistic concurrency guard.
    if patch.expected_updated_at and patch.expected_updated_at != story.updated_at:
        raise HTTPException(409, "stale update (expected_updated_at mismatch)")
    if patch.headline:
        story.canonical.headline = patch.headline
    if patch.summary:
        story.canonical.summary = patch.summary
    if patch.risk_tier:
        from ..models import RiskTier
        story.risk_tier = RiskTier(patch.risk_tier)
    story.log("review", actor="editor", note="edited")
    store.upsert(story)
    return story.model_dump(mode="json")


# --------------------------- editorial ---------------------------
@router.get("/editorial/queue")
async def review_queue(risk_tier: Optional[str] = None, limit: int = Query(20, le=100)) -> list[dict]:
    items = [store.get(sid) for sid in editorial.review_queue]
    items = [s for s in items if s]
    if risk_tier:
        items = [s for s in items if s.risk_tier.value == risk_tier]
    return [s.model_dump(mode="json") for s in items[:limit]]


class ReviewBody(BaseModel):
    decision: str  # approve | reject | request_changes
    note: Optional[str] = None
    editor_id: str = "editor"


@router.post("/stories/{story_id}/review")
async def review_story(story_id: str, body: ReviewBody) -> dict:
    story = store.get(story_id)
    if not story:
        raise HTTPException(404, "story not found")
    if body.decision == "approve":
        ok = await editorial.approve(story_id, editor_id=body.editor_id)
        if not ok:
            raise HTTPException(409, "blocked by publishing gate (unverified high-impact claims)")
    elif body.decision == "reject":
        from ..models import StoryStatus
        story.status = StoryStatus.retracted
        story.log("review", actor=body.editor_id, note=f"rejected: {body.note or ''}")
        store.upsert(story)
    else:  # request_changes
        story.log("review", actor=body.editor_id, note=f"changes requested: {body.note or ''}")
        store.upsert(story)
    return store.get(story_id).model_dump(mode="json")


@router.post("/stories/{story_id}/corrections", status_code=202)
async def correct_story(story_id: str, correction: Correction) -> dict:
    ok = await editorial.correct(story_id, correction)
    if not ok:
        raise HTTPException(404, "story not found")
    return {"story_id": story_id, "status": "corrected", "renders_reissued": True}


# --------------------------- renders ---------------------------
class RenderTarget(BaseModel):
    language: str
    platform: str
    aspect_ratio: str = "9:16"
    voice_id: Optional[str] = None


class RenderRequest(BaseModel):
    targets: list[RenderTarget]


@router.post("/stories/{story_id}/renders", status_code=202)
async def create_renders(story_id: str, req: RenderRequest) -> list[dict]:
    story = store.get(story_id)
    if not story:
        raise HTTPException(404, "story not found")
    # Generate scripts on-demand for requested languages, then render.
    from ..providers import llm
    scripts = {
        t.language: llm.generate_script(story.canonical.headline, story.canonical.summary, t.language)
        for t in req.targets
    }
    targets = [(t.language, t.platform) for t in req.targets]
    await render_svc.render({"story_id": story_id, "scripts": scripts}, targets=targets)
    story = store.get(story_id)
    return [r.model_dump(mode="json") for r in story.renders]


@router.get("/stories/{story_id}/renders/{render_id}")
async def get_render(story_id: str, render_id: str) -> dict:
    story = store.get(story_id)
    if not story:
        raise HTTPException(404, "story not found")
    for r in story.renders:
        if r.render_id == render_id:
            return r.model_dump(mode="json")
    raise HTTPException(404, "render not found")


# --------------------------- distribution ---------------------------
class PublishBody(BaseModel):
    render_ids: list[str]
    platforms: list[str]
    schedule_at: Optional[datetime] = None


@router.post("/distribution/publish", status_code=202)
async def publish_renders(body: PublishBody) -> dict:
    published = 0
    for s in store.all():
        for r in s.renders:
            if r.render_id in body.render_ids and r.state == RenderState.ready:
                r.state = RenderState.published
                published += 1
        store.upsert(s)
    return {"queued": len(body.render_ids), "published": published}


# --------------------------- sources ---------------------------
class ScoreBody(BaseModel):
    delta: float
    reason: str


@router.post("/sources/{source_id}/score")
async def score_source(source_id: str, body: ScoreBody) -> dict:
    updated = 0
    for s in store.all():
        for src in s.sources:
            if src.source_id == source_id:
                src.confidence_score = max(0.0, min(1.0, src.confidence_score + body.delta))
                updated += 1
        store.upsert(s)
    return {"source_id": source_id, "updated_refs": updated, "reason": body.reason}


# --------------------------- analytics ---------------------------
@router.get("/analytics/stories/{story_id}")
async def story_analytics(story_id: str) -> dict:
    return analytics.by_story(story_id)
