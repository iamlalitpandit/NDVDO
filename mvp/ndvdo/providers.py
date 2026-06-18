"""Provider stubs for LLM, TTS, and video rendering.

These are deterministic, offline stubs so the pipeline runs without API keys or
GPUs. Each class exposes the same interface a real provider adapter would, so
swapping in OpenAI/Anthropic/Gemini, NVIDIA Riva TTS, or an FFmpeg/GPU renderer
is a localized change behind these interfaces.

See docs/TECHNICAL_PLAN.md section 2 (AI/ML stack) and section 8 (build vs buy).
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass


# --------------------------- LLM (script + transcreation) ---------------------------
class LLMProvider:
    """Stub LLM. Real impl: foundation model API, later distilled open model."""

    model_name = "stub-llm-v0"

    def generate_script(self, headline: str, summary: str, language: str) -> str:
        # 90-120s structure: hook -> context -> what happened -> why it matters -> what's next
        intro = {
            "en": "Here's what you need to know.",
            "hi": "Yeh hai aaj ki badi khabar.",
            "ta": "இதோ இன்றைய முக்கியச் செய்தி.",
        }.get(language, "Here's what you need to know.")
        return (
            f"[HOOK] {headline}\n"
            f"[CONTEXT] {intro}\n"
            f"[WHAT HAPPENED] {summary}\n"
            f"[WHY IT MATTERS] This affects you because it shapes what comes next.\n"
            f"[WHAT'S NEXT] We'll keep tracking this story.\n"
            f"(lang={language}, model={self.model_name})"
        )


# --------------------------- TTS (voiceover) ---------------------------
@dataclass
class TTSResult:
    audio_url: str
    duration_s: float
    voice_id: str


class TTSProvider:
    """Stub TTS. Real impl: NVIDIA Riva / Indic-TTS with branded neural voices."""

    model_name = "stub-tts-v0"

    def synthesize(self, text: str, language: str) -> TTSResult:
        # Estimate duration from word count (~2.7 words/sec narration).
        words = max(1, len(text.split()))
        duration = round(words / 2.7, 1)
        voice_id = f"voice-{language}-brand1"
        digest = hashlib.sha1(text.encode()).hexdigest()[:10]
        return TTSResult(
            audio_url=f"s3://ndvdo-media/audio/{language}/{digest}.wav",
            duration_s=duration,
            voice_id=voice_id,
        )


# --------------------------- Video render ---------------------------
@dataclass
class RenderResult:
    video_url: str
    subtitle_url: str
    duration_s: float
    content_credentials: str


class VideoRenderer:
    """Stub renderer. Real impl: FFmpeg/Remotion templates, GPU-accelerated farm."""

    model_name = "stub-renderer-v0"

    def render(self, story_id: str, language: str, platform: str, audio: TTSResult) -> RenderResult:
        key = f"{story_id}/{language}/{platform}"
        digest = hashlib.sha1(key.encode()).hexdigest()[:10]
        return RenderResult(
            video_url=f"s3://ndvdo-media/video/{key}/{digest}.mp4",
            subtitle_url=f"s3://ndvdo-media/subs/{key}/{digest}.vtt",
            duration_s=audio.duration_s,
            # C2PA-style content credentials manifest reference (provenance).
            content_credentials=f"c2pa:manifest:{digest}",
        )


llm = LLMProvider()
tts = TTSProvider()
renderer = VideoRenderer()
