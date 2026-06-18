"""Enrichment service (AI Intelligence Layer).

Runs NER, claim extraction, sentiment, ranking, and risk-tier scoring to build
out the Story Object. Stubs here are heuristic; real impl uses LLM + embeddings
+ multilingual NER + a learned ranker (see docs/TECHNICAL_PLAN.md section 2).
"""
from __future__ import annotations

import re

from ..bus import TOPIC_STORY_ENRICHED, bus
from ..models import Claim, Entity, RiskTier
from ..store import store

# Topics that demand mandatory human review (high-risk routing).
_HIGH_RISK_KEYWORDS = {
    "election", "vote", "court", "verdict", "communal", "riot", "religion",
    "covid", "vaccine", "death", "killed", "attack", "scam", "fraud", "stock",
}
_MEDIUM_RISK_KEYWORDS = {"police", "protest", "minister", "policy", "tax", "ban"}

# Naive capitalized-token entity grabber for the stub.
_ENTITY_RE = re.compile(r"\b([A-Z][a-zA-Z]+(?:\s[A-Z][a-zA-Z]+)*)\b")


def _extract_entities(text: str) -> list[Entity]:
    seen: dict[str, Entity] = {}
    for match in _ENTITY_RE.findall(text):
        if match.lower() in {"the", "this", "here"}:
            continue
        if match not in seen:
            seen[match] = Entity(
                id=f"kg:{abs(hash(match)) % 100000}",
                type="org" if match.isupper() else "person",
                name=match,
                salience=0.5,
            )
    return list(seen.values())[:8]


def _score_risk(text: str) -> RiskTier:
    low = text.lower()
    if any(k in low for k in _HIGH_RISK_KEYWORDS):
        return RiskTier.high
    if any(k in low for k in _MEDIUM_RISK_KEYWORDS):
        return RiskTier.medium
    return RiskTier.low


async def enrich(message: dict) -> None:
    story = store.get(message["story_id"])
    if not story:
        return

    text = f"{story.canonical.headline}. {story.canonical.summary}"

    story.entities = _extract_entities(text)

    # Each sentence becomes a tentative claim with source-weighted confidence.
    src_conf = max((s.confidence_score for s in story.sources), default=0.5)
    sentences = [s.strip() for s in re.split(r"[.!?]", story.canonical.summary) if len(s.strip()) > 15]
    story.claims = [
        Claim(text=s, confidence=round(src_conf, 2), impact="low", status="unverified")
        for s in sentences[:5]
    ]

    story.risk_tier = _score_risk(text)
    # Bump claim impact for high-risk stories.
    if story.risk_tier == RiskTier.high:
        for c in story.claims:
            c.impact = "high"

    # Simple ranking heuristic.
    story.ranking.importance = 0.8 if story.risk_tier == RiskTier.high else 0.4
    story.ranking.novelty = 0.6
    story.ranking.personalization_potential = 0.5
    story.ranking.monetization_potential = 0.5

    story.log("enrich", note=f"entities={len(story.entities)} claims={len(story.claims)} risk={story.risk_tier.value}")
    store.upsert(story)

    await bus.publish(TOPIC_STORY_ENRICHED, {"story_id": story.story_id})
