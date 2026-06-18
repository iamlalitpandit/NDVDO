"""Script service (Video Generation Layer, step 1).

Generates a short-form script per target language via transcreation (regenerated
idiomatically from the Story Object, not literally translated from English).
Records the script as a labeled AI-generated asset (provenance invariant #4).
"""
from __future__ import annotations

from ..bus import TOPIC_SCRIPT_READY, bus
from ..models import AIGeneratedAsset
from ..providers import llm
from ..store import store


async def generate(message: dict, *, languages: list[str]) -> None:
    story = store.get(message["story_id"])
    if not story:
        return

    scripts: dict[str, str] = {}
    for lang in languages:
        script_text = llm.generate_script(
            story.canonical.headline, story.canonical.summary, lang
        )
        scripts[lang] = script_text
        story.provenance.ai_generated_assets.append(
            AIGeneratedAsset(type="script", model=llm.model_name, labeled=True)
        )

    story.log("render", note=f"scripts generated for {languages}")
    store.upsert(story)

    await bus.publish(
        TOPIC_SCRIPT_READY,
        {"story_id": story.story_id, "scripts": scripts},
    )
