"""In-memory analytics store for engagement events.

Stands in for the streaming -> columnar warehouse (Kafka -> ClickHouse/BigQuery)
described in docs/TECHNICAL_PLAN.md. Computes the North Star metric
(completion rate) and per-second drop-off curves per render.
"""
from __future__ import annotations

from collections import defaultdict


class AnalyticsStore:
    def __init__(self) -> None:
        self._events: list[dict] = []

    def record(self, event: dict) -> None:
        self._events.append(event)

    def by_story(self, story_id: str) -> dict:
        renders: dict[str, dict] = defaultdict(
            lambda: {"views": 0, "completes": 0, "watch_total_s": 0, "dropoff": defaultdict(int), "language": None}
        )
        for e in self._events:
            if e.get("story_id") != story_id:
                continue
            rid = e.get("render_id")
            r = renders[rid]
            r["language"] = e.get("language") or r["language"]
            if e["event"] == "view_start":
                r["views"] += 1
            elif e["event"] == "view_complete":
                r["completes"] += 1
                r["watch_total_s"] += e.get("duration_s", 0)
            elif e["event"] == "view_progress":
                r["dropoff"][e.get("position_s", 0)] += 1

        out = []
        for rid, r in renders.items():
            views = r["views"] or 1
            out.append(
                {
                    "render_id": rid,
                    "language": r["language"],
                    "views": r["views"],
                    "completion_rate": round(r["completes"] / views, 3),
                    "avg_watch_s": round(r["watch_total_s"] / (r["completes"] or 1), 1),
                    "dropoff_curve": [
                        {"position_s": p, "retained": r["dropoff"][p]}
                        for p in sorted(r["dropoff"])
                    ],
                }
            )
        return {"renders": out}


analytics = AnalyticsStore()
