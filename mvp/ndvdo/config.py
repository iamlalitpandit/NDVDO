"""Pipeline configuration for the MVP scaffold."""
from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass
class PipelineConfig:
    # MVP languages (EN + HI per ROADMAP Phase 0).
    languages: list[str] = field(default_factory=lambda: ["en", "hi"])
    # (language, platform) render targets.
    platforms: list[str] = field(default_factory=lambda: ["app", "whatsapp"])
    # Demo convenience: auto-approve high/medium risk without a human editor.
    auto_approve_high_risk: bool = field(
        default_factory=lambda: os.getenv("AUTO_APPROVE", "true").lower() == "true"
    )

    @property
    def targets(self) -> list[tuple[str, str]]:
        return [(lang, plat) for lang in self.languages for plat in self.platforms]


config = PipelineConfig()
