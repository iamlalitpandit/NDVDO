"""End-to-end demo: feed sample events through the pipeline and print results.

Run:  python demo.py
No API keys / GPUs needed (providers are deterministic stubs).
"""
from __future__ import annotations

import asyncio

from ndvdo.models import RawEvent, Source
from ndvdo.pipeline import wire_pipeline
from ndvdo.services import ingestion
from ndvdo.store import store

SAMPLE_EVENTS = [
    RawEvent(
        source=Source(source_id="pti-001", name="PTI", type="newswire", confidence_score=0.85),
        title="City Metro Phase 3 Opens to Public",
        body="The new metro line opened today, connecting the airport to downtown. "
        "Officials said it will cut commute times by half for thousands of daily riders.",
    ),
    RawEvent(
        source=Source(source_id="reuters-002", name="Reuters", type="newswire", confidence_score=0.9),
        title="Supreme Court Verdict on Election Petition Expected",
        body="The court is set to deliver its verdict on the disputed election petition. "
        "The decision could affect the upcoming vote and has drawn national attention.",
    ),
    # Duplicate of the first (different source) -> should merge, not create new.
    RawEvent(
        source=Source(source_id="ani-003", name="ANI", type="newswire", confidence_score=0.8),
        title="City Metro Phase 3 Opens to Public",
        body="The new metro line opened today, connecting the airport to downtown. "
        "Officials said it will cut commute times by half for thousands of daily riders.",
    ),
]


async def main() -> None:
    wire_pipeline()

    print("Feeding events through pipeline...\n")
    for ev in SAMPLE_EVENTS:
        result = await ingestion.ingest(ev)
        print(f"  ingested: {ev.title[:45]:45s} -> story {result.story_id[:8]} "
              f"(risk={result.risk_tier.value}, sources={len(result.sources)})")

    print("\n--- RESULT ---")
    print(f"Total unique stories: {len(store.all())}  (1 duplicate merged)\n")

    for s in store.all():
        print(f"[{s.status.value.upper()}] {s.canonical.headline}")
        print(f"  risk={s.risk_tier.value}  entities={len(s.entities)}  "
              f"claims={len(s.claims)}  renders={len(s.renders)}")
        for r in s.renders:
            flag = " (BREAKING)" if s.risk_tier.value == "high" else ""
            print(f"    - {r.language}/{r.platform}: {r.state.value} "
                  f"{r.duration_s}s  cc={r.content_credentials}{flag}")
        print(f"  provenance chain: {[p.stage for p in s.provenance.ingest_chain]}")
        print()

    # Show a consumer brief.
    published = store.published()
    print(f"Consumer brief (EN): {sum(1 for s in published for r in s.renders if r.language=='en')} cards ready")


if __name__ == "__main__":
    asyncio.run(main())
