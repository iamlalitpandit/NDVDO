# 2 Min News — Technical Plan

> Companion to [PRD.md](./PRD.md) and [ARCHITECTURE.md](./ARCHITECTURE.md). Concrete technology choices, AI/ML stack, infrastructure, API surface, data stores, and cost model.
>
> Note: technology choices below are **recommended defaults**, not final decisions. Validate against team skills and budget before committing.

---

## 1. Technology Stack (recommended defaults)

| Layer | Choice | Rationale |
|---|---|---|
| **Backend services** | Python (FastAPI) for AI/data services; Go or Node (NestJS) for high-throughput API/edge | Python near the ML; Go/Node for low-latency feed/API |
| **Streaming bus** | Kafka (or Redpanda / Pulsar) | Async pipeline, replayable event log |
| **Primary DB** | PostgreSQL | Story metadata, editorial state, users |
| **Document store** | PostgreSQL JSONB or MongoDB | Story Object documents |
| **Vector DB** | pgvector / Qdrant / Milvus | Clustering, dedup, semantic search |
| **Knowledge graph** | Neo4j (or Postgres + edges to start) | Entity linking |
| **Cache** | Redis | Feed, sessions, rate limits |
| **Object storage** | S3-compatible (AWS S3 / GCS / R2) | Media assets, renders |
| **CDN** | CloudFront / Cloudflare | Video delivery |
| **Search** | OpenSearch / Elasticsearch | Archive & search |
| **Mobile app** | React Native or Flutter | Cross-platform, one codebase |
| **Web** | Next.js (PWA) | Web + SSR + share pages |
| **Orchestration** | Kubernetes | Service + GPU workload scheduling |
| **Workflow engine** | Temporal (or Airflow for batch) | Long-running render/correction workflows |
| **IaC** | Terraform | Reproducible infra |
| **CI/CD** | GitHub Actions | Build/test/deploy |
| **Observability** | OpenTelemetry + Prometheus + Grafana + Loki | Tracing, metrics, logs, cost-per-video |

---

## 2. AI / ML Stack

| Capability | MVP approach | Later optimization |
|---|---|---|
| **Script generation / transcreation** | Foundation LLM via API (GPT/Claude/Gemini class) | Fine-tuned / distilled open model (Llama/Mistral) on our retention data |
| **Entity extraction (NER)** | LLM + spaCy / multilingual transformer (IndicNER) | Custom fine-tune |
| **Clustering / dedup / search** | Multilingual embeddings (e.g., multilingual-e5 / Indic embeddings) + vector DB | Domain-tuned embeddings |
| **Trend detection** | Velocity/acceleration over cluster volume + anomaly detection | Learned early-trend model |
| **Misinformation / claims** | LLM claim extraction + source-confidence rules + manipulated-media detector | Learned claim-verification model |
| **TTS (voiceover)** | NVIDIA Riva / multilingual TTS (Indic-TTS, ElevenLabs class) | Custom branded neural voices |
| **ASR (reporter uploads, source video)** | Whisper / NVIDIA Riva ASR (Indic) | Fine-tuned ASR |
| **Subtitles** | ASR + alignment; burned + sidecar (SRT/VTT) | — |
| **B-roll / visuals** | Licensed stock + owned library + retrieval; optional gen-visuals (labeled) | Curated owned library |
| **Avatar/presenter (optional)** | Avatar TTS-video (NVIDIA ACE / vendor) | Branded presenter |
| **Video render** | FFmpeg-based compositor / Remotion / MoviePy + templates | GPU-accelerated render farm |
| **Ranking / personalization** | Heuristic + lightweight model | Learned ranker on proprietary engagement data |
| **Content provenance** | C2PA content credentials manifest on every render | — |

**NVIDIA-aligned stack (for Inception positioning & GPU optimization):** NeMo (LLM/ASR), Riva (speech), Triton Inference Server (serving), TensorRT (optimized inference), ACE (avatars), CUDA render acceleration. Lead the GPU-consumption + multimodal story with these.

---

## 3. API Surface (selected)

### 3.1 Internal / Newsroom OS (REST + events)

```
POST   /v1/ingest/events            # push raw event (connector)
GET    /v1/stories/{id}             # fetch Story Object
PATCH  /v1/stories/{id}             # editorial edit / correction
POST   /v1/stories/{id}/review      # approve | reject | request-changes
POST   /v1/stories/{id}/renders     # request render {language, platform, voice}
GET    /v1/stories/{id}/renders/{rid}
POST   /v1/distribution/publish     # publish render to platform(s)
GET    /v1/editorial/queue          # review queue (filter by risk/topic)
POST   /v1/sources/{id}/score       # adjust/learn source confidence
GET    /v1/analytics/stories/{id}   # per-render engagement
```

### 3.2 Consumer App (BFF)

```
POST   /app/v1/onboarding           # languages, topics, geo
GET    /app/v1/feed/brief           # finite daily brief (ranked)
GET    /app/v1/feed/explore         # infinite explore
GET    /app/v1/breaking             # breaking + verification status
POST   /app/v1/follow               # follow topic/entity
GET    /app/v1/story/{id}/timeline  # "story so far"
GET    /app/v1/search?q=
POST   /app/v1/events               # client engagement events (per-second)
```

### 3.3 Engagement event schema (analytics)

```jsonc
{
  "event": "view_start | view_progress | view_complete | swipe | share | follow",
  "user_id": "uuid|anon",
  "render_id": "uuid",
  "story_id": "uuid",
  "language": "hi",
  "position_s": 42,        // for view_progress (per-second drop-off)
  "duration_s": 95,
  "session_id": "uuid",
  "ts": "iso8601",
  "context": { "platform": "app", "feed": "brief", "rank": 3 }
}
```

---

## 4. Data Stores Summary

| Data | Store |
|---|---|
| Story Objects | PostgreSQL JSONB (or Mongo) |
| Editorial state / users / sources | PostgreSQL |
| Embeddings | Vector DB (pgvector/Qdrant) |
| Entity graph | Neo4j (or Postgres edges) |
| Raw event log | Kafka (retained) + cold storage |
| Media & renders | S3 + CDN |
| Engagement events | Stream → columnar warehouse (ClickHouse / BigQuery) |
| Search index | OpenSearch |
| Cache / feed | Redis |

---

## 5. Environments & Delivery
- **Envs:** dev → staging → prod; separate GPU node pools.
- **Branching:** trunk-based with short-lived feature branches; PR review required.
- **Testing:** unit + contract tests on services; golden-set evals for AI outputs (script quality, claim extraction accuracy, TTS naturalness); editorial human-eval rubric.
- **Release:** canary for ranking/generation changes; feature flags for app.

---

## 6. AI Output Quality & Safety Gates
- **Golden-set evaluation** for every model/prompt change (script structure, factual fidelity to Story Object, language quality).
- **Hallucination guard:** scripts can only assert claims present (and sufficiently confident) in the Story Object; no invented facts.
- **Visual integrity:** no fabricated imagery of real events; AI visuals labeled; manipulated-media detection on ingested media.
- **Human-in-the-loop gates** by risk tier (see PRD §7).
- **Correction propagation** tested as a first-class workflow.

---

## 7. Cost Model (order-of-magnitude, India-based; planning anchors only)

| Stage | Monthly infra+AI (est.) | Main cost drivers |
|---|---|---|
| **MVP (0–3 mo)** | ~$15–40K | Rented GPU inference, LLM API, cloud baseline |
| **6 mo** | ~$60–120K | Scaled inference, app infra, more languages |
| **12 mo** | ~$150–350K | Multi-region, B2B pilot, render volume |
| **24 mo** | ~$400K–1M+ | Global scale, hybrid GPU, SLA reliability |

**Cost-control levers:**
- Track **cost per rendered video** as a first-class metric from day one.
- Batch inference (Triton dynamic batching), TensorRT optimization.
- Distill/self-host open models once volume justifies it (biggest long-term saving).
- Cache transcreations & reuse B-roll; render templates over per-video bespoke generation.
- GPU autoscaling + spot/preemptible for non-realtime render jobs.

---

## 8. Build vs. Buy (initial)
- **Buy/API early:** LLM, TTS/ASR, stock visuals, avatar — speed over ownership.
- **Build & own from start:** Story Object model, provenance/correction system, editorial workflow, engagement dataset, ranking signals. *These are the moat — never outsource them.*
- **Migrate to owned later:** models (distilled), branded voices, B-roll library.

---

## 9. Technical Risks & Mitigations

| Risk | Mitigation |
|---|---|
| AI video low completion | A/B infra from day one; completion as North Star; tune hooks/voice/pacing |
| GPU cost runaway | Cost-per-video metric, batching, distillation, spot instances |
| Pipeline reliability (async) | Temporal workflows, retries, dead-letter, idempotent stages |
| Multilingual quality | Transcreation (not translation); per-language golden-set evals; native reviewer spot-checks |
| Hallucination/defamation | Claim-grounded scripts, risk-tier human gates, provenance, fast corrections |
| Vendor lock-in | Abstract model/TTS providers behind internal interfaces |

---

*See [ROADMAP.md](./ROADMAP.md) for phased delivery, team, and milestones.*
