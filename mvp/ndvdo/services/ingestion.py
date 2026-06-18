"""Ingestion service.

Normalizes a RawEvent, stamps provenance at the first byte, computes a dedup
hash, creates (or merges into) a Story Object, and emits `story.enriched`-bound
work by publishing the raw event downstream.

Real impl: source connectors (RSS, newswire, reporter uploads, social, gov, PR,
datasets) feeding a streaming bus. Here we accept a normalized RawEvent.
"""
from __future__ import annotations

import hashlib

from ..bus import TOPIC_RAW_EVENT, bus
from ..models import Canonical, RawEvent, StoryObject
from ..store import store


def _dedup_hash(title: str, body: str) -> str:
    norm = (title.strip().lower() + "|" + body.strip().lower()[:200])
    return hashlib.sha256(norm.encode()).hexdigest()[:16]


async def ingest(event: RawEvent) -> StoryObject:
    dedup = _dedup_hash(event.title, event.body)

    existing = store.find_by_dedup(dedup)
    if existing:
        # Duplicate: attach the new source, keep one canonical story.
        existing.sources.append(event.source)
        existing.log("ingest", note=f"duplicate merged from {event.source.source_id}")
        store.upsert(existing)
        return existing

    story = StoryObject(
        dedup_hash=dedup,
        canonical=Canonical(headline=event.title, summary=event.body[:280], geo=event.geo),
        sources=[event.source],
    )
    story.log("ingest", note=f"ingested from {event.source.source_id}")
    store.upsert(story)

    # Hand off to enrichment.
    await bus.publish(TOPIC_RAW_EVENT, {"story_id": story.story_id})
    return story
