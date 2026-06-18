"""In-memory Story Object store.

Stands in for PostgreSQL (JSONB) + dedup index in the MVP scaffold.
Thread-safety is not a concern here (single-process async demo).
"""
from __future__ import annotations

from .models import StoryObject


class StoryStore:
    def __init__(self) -> None:
        self._by_id: dict[str, StoryObject] = {}
        self._by_dedup: dict[str, str] = {}  # dedup_hash -> story_id

    def upsert(self, story: StoryObject) -> StoryObject:
        self._by_id[story.story_id] = story
        if story.dedup_hash:
            self._by_dedup[story.dedup_hash] = story.story_id
        return story

    def get(self, story_id: str) -> StoryObject | None:
        return self._by_id.get(story_id)

    def find_by_dedup(self, dedup_hash: str) -> StoryObject | None:
        sid = self._by_dedup.get(dedup_hash)
        return self._by_id.get(sid) if sid else None

    def all(self) -> list[StoryObject]:
        return list(self._by_id.values())

    def published(self) -> list[StoryObject]:
        return [s for s in self._by_id.values() if any(r.state.value == "published" for r in s.renders)]


store = StoryStore()
