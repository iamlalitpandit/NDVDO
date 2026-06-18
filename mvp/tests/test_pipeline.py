"""End-to-end pipeline tests for the MVP scaffold."""
from __future__ import annotations

import pytest

from ndvdo.models import RawEvent, RiskTier, Source, StoryStatus
from ndvdo.pipeline import wire_pipeline
from ndvdo.services import ingestion
from ndvdo.store import store


@pytest.fixture(autouse=True)
def _wire():
    wire_pipeline()
    # Reset the in-memory store between tests.
    store._by_id.clear()
    store._by_dedup.clear()
    yield


def _event(title: str, body: str, conf: float = 0.85, sid: str = "s1") -> RawEvent:
    return RawEvent(
        source=Source(source_id=sid, name="Test", type="newswire", confidence_score=conf),
        title=title,
        body=body,
    )


@pytest.mark.asyncio
async def test_low_risk_story_publishes_end_to_end():
    ev = _event(
        "City Park Reopens After Renovation",
        "The central park reopened today with new walking trails and gardens.",
    )
    story = await ingestion.ingest(ev)

    assert story.risk_tier == RiskTier.low
    assert story.status == StoryStatus.published
    # 2 languages x 2 platforms = 4 renders, all published.
    assert len(story.renders) == 4
    assert all(r.state.value == "published" for r in story.renders)
    # Provenance chain covers the full flow.
    stages = [p.stage for p in story.provenance.ingest_chain]
    for s in ["ingest", "enrich", "review", "render", "publish"]:
        assert s in stages


@pytest.mark.asyncio
async def test_high_risk_routes_through_review_and_publishes_after_verification():
    ev = _event(
        "Court Verdict on Election Petition Announced",
        "The court delivered its verdict on the disputed election petition today.",
    )
    story = await ingestion.ingest(ev)

    assert story.risk_tier == RiskTier.high
    # auto_approve_high_risk (demo default) verifies high-impact claims then publishes.
    assert story.status == StoryStatus.published
    assert all(c.status == "verified" for c in story.claims if c.impact == "high")


@pytest.mark.asyncio
async def test_duplicate_events_merge_into_one_story():
    title = "Bridge Construction Completed Ahead of Schedule"
    body = "The new river bridge was completed two months early, officials confirmed."
    s1 = await ingestion.ingest(_event(title, body, sid="src-a"))
    s2 = await ingestion.ingest(_event(title, body, sid="src-b"))

    assert s1.story_id == s2.story_id
    assert len(store.all()) == 1
    assert len(s1.sources) == 2


@pytest.mark.asyncio
async def test_ai_assets_are_labeled():
    story = await ingestion.ingest(
        _event("New Library Opens Downtown", "A new public library opened downtown today.")
    )
    assert story.provenance.ai_generated_assets
    assert all(a.labeled for a in story.provenance.ai_generated_assets)
