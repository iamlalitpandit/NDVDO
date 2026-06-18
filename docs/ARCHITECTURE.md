# 2 Min News — System Architecture

> Companion to [PRD.md](./PRD.md). Defines the layered architecture, the central data model (Story Object), services, and data flow.

---

## 1. Architectural Principle

Everything centers on the **Story Object** — a structured, language-agnostic, format-agnostic representation of an event. We never store "an article" or "a video" as the source of truth; we store the Story Object and *render* outputs (videos, posts, captions) in any language for any platform.

```
RAW EVENTS ──▶ STORY OBJECT (canonical truth) ──▶ RENDERS (video/post per language/platform)
                      ▲                                        │
                      └──────── analytics feedback ◀───────────┘
```

---

## 2. Layered Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│  DISTRIBUTION LAYER                                                     │
│  Mobile App │ Web/PWA │ YouTube Shorts │ IG Reels │ X │ WhatsApp │ TG │ OTT │
├──────────────────────────────────────────────────────────────────────┤
│  VIDEO GENERATION LAYER                                                 │
│  Script ▶ Storyboard/B-roll ▶ Voiceover(TTS) ▶ Subtitles ▶ Transcreate ▶ Render │
├──────────────────────────────────────────────────────────────────────┤
│  EDITORIAL LAYER (Trust)                                                │
│  Risk routing │ Human approval │ Fact-check │ Source confidence │ Corrections │
├──────────────────────────────────────────────────────────────────────┤
│  AI INTELLIGENCE LAYER  → produces & enriches the STORY OBJECT          │
│  NER │ Clustering │ Trend detection │ Dedup │ Misinfo/claims │ Sentiment │ Ranking │
├──────────────────────────────────────────────────────────────────────┤
│  CONTENT INGESTION LAYER                                                │
│  RSS │ Newswire │ Reporter uploads │ Social monitor │ Gov feeds │ PR inbox │ Datasets │
└──────────────────────────────────────────────────────────────────────┘
        ▲                                                            │
        └──────────────── ANALYTICS LAYER (closed feedback loop) ────┘
   watch time · completion · retention · topic/lang performance · editorial insights
```

---

## 3. Layer Responsibilities

### 3.1 Content Ingestion Layer
- **Connectors:** RSS, newswire/newsroom feeds, reporter mobile uploads, social monitoring (X/YT/IG/public Telegram), government notification scrapers, press-release inbox, public datasets (elections/weather/finance/sports).
- Normalizes everything into a **raw event stream** with mandatory metadata: source, timestamp, geo, raw confidence, media assets, original language.
- **Immutable provenance chain** attached at first byte (cannot be added later).
- Ingest-time dedup hash.
- Tech: streaming bus (Kafka/Pulsar), object storage for media, vector DB for similarity.

### 3.2 AI Intelligence Layer (builds the Story Object)
- **Entity extraction (NER):** people, orgs, places, laws, tickers → linked to a knowledge graph.
- **Topic clustering:** group reports about the same event across sources & languages.
- **Trend detection:** velocity + acceleration of clusters (catch emerging stories early).
- **Dedup:** collapse cluster into one canonical Story Object.
- **Misinformation / claim detection:** extract claims, score against source confidence & prior corrections, flag synthetic/manipulated media.
- **Sentiment & stance:** per-source bias/tone.
- **Story ranking:** importance × novelty × personalization-potential × monetization-potential.

### 3.3 Editorial Layer (the trust differentiator)
- **Risk-scored routing:** auto-publish low-risk; mandatory human approval for high-risk.
- **Fact-check workflow:** claim-level sign-off + linked evidence.
- **Source confidence scoring:** learns; corrected sources decay.
- **Correction management:** correcting a Story Object flags/re-renders downstream outputs; public correction log.

### 3.4 Video Generation Layer
- **Script generation:** from Story Object; 90–120s structure (hook → context → what happened → why it matters → what's next).
- **Storyboard/B-roll:** match licensed/owned/generated visuals to beats; never fabricate imagery of real events; label AI visuals.
- **Voiceover (TTS):** branded voices per language.
- **Subtitles:** burned + sidecar (drives silent-autoplay completion).
- **Transcreation:** regenerate script idiomatically per language **from the Story Object**, not from the English script.
- **Render:** vertical-first, multi-aspect-ratio; embed watermark + provenance (C2PA-style content credentials).

### 3.5 Distribution Layer
- **Owned:** mobile app, web/PWA.
- **Syndicated:** Shorts, Reels, X, WhatsApp Channels, Telegram, OTT.
- **Format adapter:** auto-resize/reformat per platform from one render.
- WhatsApp/Telegram prioritized early (high reach, push-based, low CAC).

### 3.6 Analytics Layer (the flywheel)
- Per-second drop-off curves, completion, engagement, retention cohorts, topic/language performance, editorial insights.
- **Closed loop:** feeds ranking (what to cover), script generation (which hooks retain), voice/format selection (A/B winners). This proprietary dataset is the moat.

---

## 4. Story Object — Canonical Data Model

```jsonc
{
  "story_id": "uuid",
  "status": "draft | in_review | published | corrected | retracted",
  "risk_tier": "low | medium | high",
  "created_at": "iso8601",
  "updated_at": "iso8601",

  "canonical": {
    "headline": "language-neutral summary",
    "category": ["politics", "sports", ...],
    "geo": { "country": "IN", "state": "...", "city": "...", "lat": 0, "lng": 0 },
    "timeline": [ { "ts": "iso8601", "event": "..." } ]
  },

  "entities": [
    { "id": "kg:Q123", "type": "person|org|place|law|ticker", "name": "...", "role": "..." }
  ],

  "claims": [
    {
      "claim_id": "uuid",
      "text": "factual claim",
      "confidence": 0.0,
      "status": "unverified | verified | disputed | false",
      "evidence": [ { "source_id": "...", "url": "...", "note": "..." } ],
      "checked_by": "editor_id | null"
    }
  ],

  "sources": [
    { "source_id": "...", "name": "...", "url": "...", "confidence_score": 0.0, "ingested_at": "iso8601" }
  ],

  "provenance": {
    "ingest_chain": [ { "stage": "ingest|enrich|review|render", "ts": "iso8601", "actor": "system|editor_id" } ],
    "ai_generated_assets": [ { "asset_id": "...", "type": "voice|visual|script", "model": "...", "labeled": true } ]
  },

  "ranking": {
    "importance": 0.0, "novelty": 0.0, "personalization_potential": 0.0, "monetization_potential": 0.0
  },

  "renders": [
    {
      "render_id": "uuid",
      "language": "hi",
      "platform": "app|shorts|reels|whatsapp",
      "aspect_ratio": "9:16",
      "script_id": "...",
      "voice_id": "...",
      "video_url": "...",
      "subtitle_url": "...",
      "duration_s": 95,
      "content_credentials": "c2pa-manifest-ref",
      "state": "queued|rendering|ready|published|flagged"
    }
  ],

  "corrections": [
    { "ts": "iso8601", "claim_id": "...", "old": "...", "new": "...", "reason": "...", "by": "editor_id" }
  ]
}
```

**Key invariants**
- Renders are **derived**, never authoritative. Correct the Story Object → re-render.
- Provenance is **append-only**.
- Claims carry confidence + status; high-risk stories cannot publish with unverified high-impact claims.

---

## 5. Service Decomposition (microservices)

| Service | Responsibility |
|---|---|
| `ingestion-gateway` | Source connectors, normalization, provenance init, dedup hash |
| `enrichment-service` | NER, clustering, trend, dedup, claims, sentiment (AI Intelligence) |
| `story-service` | Story Object CRUD, state machine, knowledge-graph links |
| `ranking-service` | Story & feed ranking; consumes analytics signals |
| `editorial-service` | Review queues, risk routing, fact-check, corrections, source scoring |
| `script-service` | Script + transcreation generation |
| `media-service` | TTS, subtitles, B-roll assembly, render orchestration, C2PA stamping |
| `distribution-service` | Platform adapters & publishing (app, WA/TG, Shorts, Reels, OTT) |
| `feed-service` | Consumer feed assembly, personalization, "story so far" timelines |
| `analytics-service` | Event ingestion, metrics, cohorts, feedback signals |
| `notification-service` | Push/WhatsApp/Telegram dispatch with rate discipline |
| `identity-service` | Auth, roles (consumer/editor/admin), entitlements |

---

## 6. End-to-End Data Flow (happy path)

1. **Ingest:** connector pulls item → `ingestion-gateway` normalizes, stamps provenance, dedup hash → emits `raw.event`.
2. **Enrich:** `enrichment-service` runs NER/clustering/claims/sentiment → creates/updates Story Object via `story-service`.
3. **Rank & route:** `ranking-service` scores; `editorial-service` assigns risk tier.
   - Low risk → auto-continue.
   - Medium/high → human review queue (approve/edit/reject).
4. **Generate:** `script-service` writes 90–120s script + transcreations; `media-service` produces TTS, subtitles, B-roll, renders vertical video, stamps content credentials.
5. **Distribute:** `distribution-service` publishes renders to app feed + selected platforms via adapters.
6. **Measure:** `analytics-service` captures per-second engagement → feeds `ranking-service` and generation prompts/voice selection.
7. **Correct (if needed):** editor updates Story Object → all affected renders flagged/re-rendered → public correction log updated.

---

## 7. Cross-Cutting Concerns

- **Trust & Safety:** provenance everywhere; AI visuals labeled; manipulated-media detection; correction SLAs.
- **Observability:** tracing across the async pipeline; per-stage latency; cost-per-video metric emitted by `media-service`.
- **Resilience:** queues with retries + dead-letter; idempotent stage handlers; render jobs resumable.
- **Multi-tenancy (for Newsroom OS):** services namespaced by tenant; per-tenant branding, voices, source sets, and publishing targets — same core engine.
- **Security:** RBAC for editorial; signed media URLs; PII minimization; audit log on every editorial action.

---

## 8. Newsroom OS (B2B) Reuse

The B2B product is **the same engine, multi-tenant**: a publisher/brand brings its own sources, branding, and voices; uses the editorial + generation + distribution layers via dashboard or API; outputs branded multilingual short video. No separate codebase — tenancy + theming + API surface.

---

*See [TECHNICAL_PLAN.md](./TECHNICAL_PLAN.md) for the concrete stack, AI models, infra, APIs, and costs.*
