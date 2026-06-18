"""Publish service (Distribution Layer).

Marks ready renders as published to their target platforms and flips the Story
Object to `published`. Real impl: per-platform adapters (app feed, WhatsApp,
Telegram, Shorts, Reels, OTT) with scheduling and rate discipline.
"""
from __future__ import annotations

from datetime import datetime, timezone

from ..bus import TOPIC_PUBLISHED, bus
from ..models import RenderState, StoryStatus
from ..store import store


async def publish(message: dict) -> None:
    story = store.get(message["story_id"])
    if not story:
        return

    now = datetime.now(timezone.utc)
    published = 0
    for r in story.renders:
        if r.state == RenderState.ready:
            r.state = RenderState.published
            r.published_at = now
            published += 1

    if published:
        story.status = StoryStatus.published
        story.log("publish", note=f"published {published} renders")
        store.upsert(story)
        await bus.publish(TOPIC_PUBLISHED, {"story_id": story.story_id})
