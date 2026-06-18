"""Consumer app BFF router — implements the /app/v1 surface of openapi.yaml.

Wired to the same store + analytics. Every screen emits per-second engagement
events that feed the proprietary retention dataset (the moat).
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from ..analytics import analytics
from ..store import store

router = APIRouter(prefix="/app/v1", tags=["app"])

# In-memory per-user prefs/follows (stand-in for identity-service + reco store).
_prefs: dict = {}
_follows: list[dict] = []


def _card(story, render) -> dict:
    return {
        "story_id": story.story_id,
        "render_id": render.render_id,
        "headline": story.canonical.headline,
        "category": story.canonical.category,
        "language": render.language,
        "video_url": render.video_url,
        "subtitle_url": render.subtitle_url,
        "duration_s": render.duration_s,
        "is_breaking": story.risk_tier.value == "high",
        "published_at": render.published_at.isoformat() if render.published_at else None,
    }


def _published_cards(language: str) -> list[dict]:
    cards = []
    for s in store.published():
        for r in s.renders:
            if r.language == language and r.state.value == "published":
                cards.append(_card(s, r))
    return cards


class Onboarding(BaseModel):
    languages: list[str]
    topics: list[str]
    geo: Optional[dict] = None


@router.post("/onboarding")
async def onboarding(body: Onboarding) -> dict:
    _prefs.update(body.model_dump())
    return {"saved": True, "languages": body.languages, "topics": body.topics}


@router.get("/feed/brief")
async def feed_brief(language: str = "en") -> dict:
    cards = _published_cards(language)
    # Editorial importance floor: breaking first. Finite list (it "ends").
    cards.sort(key=lambda c: c["is_breaking"], reverse=True)
    return {"brief_id": "brief-1", "total": len(cards), "items": cards[:10]}


@router.get("/feed/explore")
async def feed_explore(language: str = "en", cursor: Optional[str] = None) -> dict:
    cards = _published_cards(language)
    return {"items": cards, "next_cursor": None}


@router.get("/breaking")
async def breaking() -> list[dict]:
    out = []
    for s in store.published():
        if s.risk_tier.value != "high":
            continue
        # Verification status derived from high-impact claim states.
        high = [c for c in s.claims if c.impact == "high"]
        if high and all(c.status == "verified" for c in high):
            status = "verified"
        elif any(c.status == "verified" for c in high):
            status = "partially_verified"
        else:
            status = "developing"
        for r in s.renders:
            if r.language == "en" and r.state.value == "published":
                card = _card(s, r)
                card["verification_status"] = status
                out.append(card)
    return out


class Follow(BaseModel):
    type: str  # topic | entity
    value: str


@router.post("/follow")
async def follow(body: Follow) -> dict:
    _follows.append(body.model_dump())
    return {"followed": True, "type": body.type, "value": body.value}


@router.get("/story/{story_id}/timeline")
async def timeline(story_id: str) -> dict:
    story = store.get(story_id)
    if not story:
        raise HTTPException(404, "story not found")
    tl = [{"ts": e.ts.isoformat(), "event": e.event} for e in story.canonical.timeline]
    if not tl:
        # Fall back to provenance milestones so "story so far" always has content.
        tl = [{"ts": p.ts.isoformat(), "event": f"{p.stage}: {p.note or ''}".strip()}
              for p in story.provenance.ingest_chain]
    tl.sort(key=lambda x: x["ts"], reverse=True)
    return {"story_id": story_id, "headline": story.canonical.headline, "timeline": tl}


@router.get("/search")
async def search(q: str = Query(...)) -> dict:
    ql = q.lower()
    cards = []
    for s in store.published():
        if ql in s.canonical.headline.lower() or any(ql in e.name.lower() for e in s.entities):
            for r in s.renders:
                if r.state.value == "published":
                    cards.append(_card(s, r))
                    break
    return {"items": cards}


@router.post("/events", status_code=202)
async def events(batch: list[dict]) -> dict:
    for e in batch:
        analytics.record(e)
    return {"accepted": len(batch)}
