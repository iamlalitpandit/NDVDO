"""Editorial service (Trust Layer).

Risk-scored routing + the high-risk publishing gate (Story Object invariant #3).
- low risk  -> auto-approve (eligible for auto-publish)
- med/high  -> queued for human review

In the demo, an `auto_approve_high_risk` flag lets the pipeline run end-to-end
without a human; in production this is the mandatory human-in-the-loop gate.
"""
from __future__ import annotations

from ..bus import TOPIC_STORY_APPROVED, bus
from ..models import RiskTier, StoryStatus
from ..store import store

# In-process review queue (stand-in for editorial-service queue table).
review_queue: list[str] = []


def _publishing_gate_ok(story) -> bool:
    """Invariant #3: high-risk story cannot publish with high-impact unverified/disputed claims."""
    if story.risk_tier != RiskTier.high:
        return True
    blocking = [
        c for c in story.claims
        if c.impact == "high" and c.status in {"unverified", "disputed"}
    ]
    return len(blocking) == 0


async def route(message: dict, *, auto_approve_high_risk: bool = False) -> None:
    story = store.get(message["story_id"])
    if not story:
        return

    if story.risk_tier == RiskTier.low:
        story.status = StoryStatus.approved
        story.log("review", note="auto-approved (low risk)")
        store.upsert(story)
        await bus.publish(TOPIC_STORY_APPROVED, {"story_id": story.story_id})
        return

    # Medium/high risk -> human review.
    story.status = StoryStatus.in_review
    if story.story_id not in review_queue:
        review_queue.append(story.story_id)
    story.log("review", note=f"queued for human review (risk={story.risk_tier.value})")
    store.upsert(story)

    if auto_approve_high_risk:
        # Simulate an editor verifying claims, then approving.
        await approve(story.story_id, editor_id="demo-editor")


async def approve(story_id: str, editor_id: str) -> bool:
    """Editor approves a story. Returns False if the publishing gate blocks it."""
    story = store.get(story_id)
    if not story:
        return False

    # Editor verifies high-impact claims as part of fact-check.
    for c in story.claims:
        if c.impact == "high" and c.status == "unverified":
            c.status = "verified"
            c.checked_by = editor_id

    if not _publishing_gate_ok(story):
        story.log("review", actor=editor_id, note="BLOCKED by publishing gate")
        store.upsert(story)
        return False

    story.status = StoryStatus.approved
    if story_id in review_queue:
        review_queue.remove(story_id)
    story.log("review", actor=editor_id, note="approved")
    store.upsert(story)
    await bus.publish(TOPIC_STORY_APPROVED, {"story_id": story_id})
    return True
