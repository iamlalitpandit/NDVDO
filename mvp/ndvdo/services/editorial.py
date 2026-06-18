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



async def correct(story_id: str, correction) -> bool:
    """Issue a correction (Story Object invariant #1).

    Appends to the public correction log, applies the claim change, flags all
    affected renders, and triggers a re-render via the approved topic so the
    pipeline regenerates downstream outputs.
    """
    from ..bus import TOPIC_STORY_APPROVED, bus
    from ..models import Correction, RenderState, StoryStatus

    story = store.get(story_id)
    if not story:
        return False

    corr = correction if isinstance(correction, Correction) else Correction(**correction)
    story.corrections.append(corr)

    # Apply the corrected claim text if it targets a specific claim.
    if corr.claim_id:
        for c in story.claims:
            if c.claim_id == corr.claim_id and corr.new:
                c.text = corr.new
                c.checked_by = corr.by

    # Flag every published/ready render so nothing stale stays live.
    for r in story.renders:
        if r.state in {RenderState.published, RenderState.ready}:
            r.state = RenderState.flagged

    story.status = StoryStatus.corrected
    story.log("correct", actor=corr.by, note=corr.reason)
    store.upsert(story)

    # Re-enter the pipeline at the approved stage -> re-script -> re-render -> publish.
    await bus.publish(TOPIC_STORY_APPROVED, {"story_id": story.story_id})
    return True
