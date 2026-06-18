"""Render service (Video Generation Layer, step 2).

For each (language, platform) target: synthesize voiceover (TTS), assemble +
render the vertical video, stamp C2PA-style content credentials, and attach a
Render to the Story Object. Records voice/subtitle as labeled AI assets.
"""
from __future__ import annotations

from ..bus import TOPIC_RENDER_READY, bus
from ..models import AIGeneratedAsset, Render, RenderState
from ..providers import renderer, tts
from ..store import store


async def render(message: dict, *, targets: list[tuple[str, str]]) -> None:
    """targets: list of (language, platform) tuples."""
    story = store.get(message["story_id"])
    if not story:
        return
    scripts: dict[str, str] = message.get("scripts", {})

    for language, platform in targets:
        script_text = scripts.get(language, "")
        if not script_text:
            continue

        audio = tts.synthesize(script_text, language)
        result = renderer.render(story.story_id, language, platform, audio)

        story.provenance.ai_generated_assets.append(
            AIGeneratedAsset(type="voice", model=tts.model_name, labeled=True)
        )
        story.provenance.ai_generated_assets.append(
            AIGeneratedAsset(type="subtitle", model=renderer.model_name, labeled=True)
        )

        story.renders.append(
            Render(
                language=language,
                platform=platform,
                voice_id=audio.voice_id,
                video_url=result.video_url,
                subtitle_url=result.subtitle_url,
                duration_s=result.duration_s,
                content_credentials=result.content_credentials,
                state=RenderState.ready,
            )
        )

    story.log("render", note=f"rendered {len(targets)} variants")
    store.upsert(story)

    await bus.publish(TOPIC_RENDER_READY, {"story_id": story.story_id})
