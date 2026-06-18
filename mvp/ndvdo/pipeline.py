"""Wires the pipeline stages onto the event bus.

Flow (topics in parentheses):
  ingest (raw.event)
    -> enrichment (story.enriched)
    -> editorial (story.approved)
    -> script (script.ready)
    -> render (render.ready)
    -> publish (story.published)

Call wire_pipeline() once at startup. Then feed RawEvents via ingestion.ingest().
"""
from __future__ import annotations

from .bus import (
    TOPIC_RAW_EVENT,
    TOPIC_RENDER_READY,
    TOPIC_SCRIPT_READY,
    TOPIC_STORY_APPROVED,
    TOPIC_STORY_ENRICHED,
    bus,
)
from .config import PipelineConfig, config as default_config
from .services import editorial, enrichment, publish, render, script

_wired = False


def wire_pipeline(cfg: PipelineConfig | None = None) -> None:
    global _wired
    if _wired:
        return
    cfg = cfg or default_config

    bus.subscribe(TOPIC_RAW_EVENT, enrichment.enrich)

    async def _route(msg: dict) -> None:
        await editorial.route(msg, auto_approve_high_risk=cfg.auto_approve_high_risk)

    bus.subscribe(TOPIC_STORY_ENRICHED, _route)

    async def _script(msg: dict) -> None:
        await script.generate(msg, languages=cfg.languages)

    bus.subscribe(TOPIC_STORY_APPROVED, _script)

    async def _render(msg: dict) -> None:
        await render.render(msg, targets=cfg.targets)

    bus.subscribe(TOPIC_SCRIPT_READY, _render)

    bus.subscribe(TOPIC_RENDER_READY, publish.publish)

    _wired = True
