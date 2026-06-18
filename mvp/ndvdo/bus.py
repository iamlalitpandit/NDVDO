"""Minimal in-memory async pub/sub event bus.

Stands in for Kafka/Pulsar in the MVP scaffold. The topic names and the
publish/subscribe contract match what a real broker would expose, so swapping
in a real client later is a localized change.
"""
from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Awaitable, Callable

Handler = Callable[[dict], Awaitable[None]]


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[str, list[Handler]] = defaultdict(list)

    def subscribe(self, topic: str, handler: Handler) -> None:
        self._subscribers[topic].append(handler)

    async def publish(self, topic: str, message: dict) -> None:
        handlers = self._subscribers.get(topic, [])
        # Sequential await keeps the demo deterministic & easy to trace.
        for handler in handlers:
            await handler(message)


# Topic constants (the pipeline's contract)
TOPIC_RAW_EVENT = "raw.event"
TOPIC_STORY_ENRICHED = "story.enriched"
TOPIC_STORY_APPROVED = "story.approved"
TOPIC_SCRIPT_READY = "script.ready"
TOPIC_RENDER_READY = "render.ready"
TOPIC_PUBLISHED = "story.published"


# Single shared bus instance for the scaffold.
bus = EventBus()
