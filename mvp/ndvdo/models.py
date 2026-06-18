"""Pydantic models for the Story Object and pipeline messages.

Mirrors docs/schema/STORY_OBJECT.md. Kept intentionally lean for the MVP
scaffold; production would generate these from the JSON Schema / OpenAPI spec.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


# --------------------------- enums ---------------------------
class StoryStatus(str, Enum):
    draft = "draft"
    in_review = "in_review"
    approved = "approved"
    published = "published"
    corrected = "corrected"
    retracted = "retracted"


class RiskTier(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class RenderState(str, Enum):
    queued = "queued"
    rendering = "rendering"
    ready = "ready"
    published = "published"
    flagged = "flagged"
    failed = "failed"


# --------------------------- nested models ---------------------------
class Geo(BaseModel):
    country: Optional[str] = None
    state: Optional[str] = None
    city: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None


class TimelineEntry(BaseModel):
    ts: datetime = Field(default_factory=_now)
    event: str


class Canonical(BaseModel):
    headline: str
    summary: str = ""
    category: list[str] = Field(default_factory=list)
    geo: Optional[Geo] = None
    timeline: list[TimelineEntry] = Field(default_factory=list)


class Entity(BaseModel):
    id: str
    type: str
    name: str
    role: Optional[str] = None
    salience: float = 0.0


class Claim(BaseModel):
    claim_id: str = Field(default_factory=_uuid)
    text: str
    confidence: float = 0.0
    impact: str = "low"  # low | medium | high
    status: str = "unverified"  # unverified | verified | disputed | false
    checked_by: Optional[str] = None


class Source(BaseModel):
    source_id: str
    name: str
    url: Optional[str] = None
    type: str = "rss"
    original_language: str = "en"
    confidence_score: float = 0.5
    ingested_at: datetime = Field(default_factory=_now)


class ProvenanceEvent(BaseModel):
    stage: str  # ingest | enrich | review | render | publish | correct
    ts: datetime = Field(default_factory=_now)
    actor: str = "system"
    note: Optional[str] = None


class AIGeneratedAsset(BaseModel):
    asset_id: str = Field(default_factory=_uuid)
    type: str  # voice | visual | script | subtitle | avatar
    model: str
    labeled: bool = True


class Provenance(BaseModel):
    ingest_chain: list[ProvenanceEvent] = Field(default_factory=list)
    ai_generated_assets: list[AIGeneratedAsset] = Field(default_factory=list)


class Ranking(BaseModel):
    importance: float = 0.0
    novelty: float = 0.0
    personalization_potential: float = 0.0
    monetization_potential: float = 0.0
    trend_velocity: float = 0.0
    trend_acceleration: float = 0.0


class Render(BaseModel):
    render_id: str = Field(default_factory=_uuid)
    language: str
    platform: str
    aspect_ratio: str = "9:16"
    script_id: Optional[str] = None
    voice_id: Optional[str] = None
    video_url: Optional[str] = None
    subtitle_url: Optional[str] = None
    duration_s: float = 0.0
    content_credentials: Optional[str] = None
    state: RenderState = RenderState.queued
    published_at: Optional[datetime] = None


class Correction(BaseModel):
    ts: datetime = Field(default_factory=_now)
    claim_id: Optional[str] = None
    old: Optional[str] = None
    new: Optional[str] = None
    reason: str
    by: str


class StoryObject(BaseModel):
    story_id: str = Field(default_factory=_uuid)
    status: StoryStatus = StoryStatus.draft
    risk_tier: RiskTier = RiskTier.low
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)
    dedup_hash: Optional[str] = None
    tenant_id: Optional[str] = None

    canonical: Canonical
    entities: list[Entity] = Field(default_factory=list)
    claims: list[Claim] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)
    provenance: Provenance = Field(default_factory=Provenance)
    ranking: Ranking = Field(default_factory=Ranking)
    renders: list[Render] = Field(default_factory=list)
    corrections: list[Correction] = Field(default_factory=list)

    def touch(self) -> None:
        self.updated_at = _now()

    def log(self, stage: str, actor: str = "system", note: str | None = None) -> None:
        self.provenance.ingest_chain.append(ProvenanceEvent(stage=stage, actor=actor, note=note))
        self.touch()


# --------------------------- pipeline messages ---------------------------
class RawEvent(BaseModel):
    ingest_id: str = Field(default_factory=_uuid)
    source: Source
    title: str
    body: str
    media: list[str] = Field(default_factory=list)
    geo: Optional[Geo] = None
    fetched_at: datetime = Field(default_factory=_now)
