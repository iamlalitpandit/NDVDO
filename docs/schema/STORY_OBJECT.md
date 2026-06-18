# Story Object — Detailed Schema & ER Diagram

The **Story Object** is the canonical, language-agnostic, format-agnostic representation of a news event. Every video/post is a *render* derived from it. Renders are never authoritative; correct the Story Object → re-render. Provenance is append-only.

---

## 1. JSON Schema (Draft 2020-12)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://neelverse.studio/schemas/story-object.schema.json",
  "title": "StoryObject",
  "type": "object",
  "required": ["story_id", "status", "risk_tier", "created_at", "updated_at", "canonical", "sources", "provenance"],
  "additionalProperties": false,
  "properties": {
    "story_id": { "type": "string", "format": "uuid" },
    "status": { "type": "string", "enum": ["draft", "in_review", "approved", "published", "corrected", "retracted"] },
    "risk_tier": { "type": "string", "enum": ["low", "medium", "high"],
      "description": "Drives editorial routing. low=auto-publish eligible; medium/high=mandatory human approval." },
    "created_at": { "type": "string", "format": "date-time" },
    "updated_at": { "type": "string", "format": "date-time" },
    "dedup_hash": { "type": "string", "description": "Stable hash of the canonical event; collapses duplicates at ingest." },
    "tenant_id": { "type": ["string", "null"], "description": "Multi-tenant Newsroom OS. Null for first-party 2 Min News." },

    "canonical": {
      "type": "object",
      "required": ["headline", "category"],
      "additionalProperties": false,
      "properties": {
        "headline": { "type": "string", "description": "Language-neutral summary headline." },
        "summary":  { "type": "string", "description": "Neutral 1-3 sentence factual summary." },
        "category": { "type": "array", "minItems": 1, "items": {
          "type": "string",
          "enum": ["politics","business","sports","tech","world","national","local","entertainment","health","science","weather","crime","explainer"] } },
        "geo": { "type": "object", "additionalProperties": false, "properties": {
          "country": { "type": "string", "description": "ISO 3166-1 alpha-2" },
          "state": { "type": "string" }, "city": { "type": "string" },
          "lat": { "type": "number", "minimum": -90, "maximum": 90 },
          "lng": { "type": "number", "minimum": -180, "maximum": 180 } } },
        "timeline": { "type": "array", "items": {
          "type": "object", "required": ["ts","event"], "additionalProperties": false, "properties": {
            "ts": { "type": "string", "format": "date-time" }, "event": { "type": "string" } } } }
      }
    },

    "entities": { "type": "array", "items": {
      "type": "object", "required": ["id","type","name"], "additionalProperties": false, "properties": {
        "id": { "type": "string", "description": "KG id, e.g. kg:Q123" },
        "type": { "type": "string", "enum": ["person","org","place","law","ticker","event","product"] },
        "name": { "type": "string" }, "role": { "type": "string" },
        "salience": { "type": "number", "minimum": 0, "maximum": 1 } } } },

    "claims": { "type": "array", "items": {
      "type": "object", "required": ["claim_id","text","confidence","status"], "additionalProperties": false, "properties": {
        "claim_id": { "type": "string", "format": "uuid" },
        "text": { "type": "string" },
        "confidence": { "type": "number", "minimum": 0, "maximum": 1 },
        "impact": { "type": "string", "enum": ["low","medium","high"], "description": "Defamation/harm potential if wrong." },
        "status": { "type": "string", "enum": ["unverified","verified","disputed","false"] },
        "evidence": { "type": "array", "items": {
          "type": "object", "required": ["source_id"], "additionalProperties": false, "properties": {
            "source_id": { "type": "string" }, "url": { "type": "string", "format": "uri" }, "note": { "type": "string" } } } },
        "checked_by": { "type": ["string","null"], "description": "Editor id, or null if unchecked." } } } },

    "sources": { "type": "array", "minItems": 1, "items": {
      "type": "object", "required": ["source_id","name","ingested_at"], "additionalProperties": false, "properties": {
        "source_id": { "type": "string" }, "name": { "type": "string" }, "url": { "type": "string", "format": "uri" },
        "type": { "type": "string", "enum": ["rss","newswire","reporter","social","gov","press_release","dataset"] },
        "original_language": { "type": "string", "description": "BCP-47, e.g. hi, en, ta" },
        "confidence_score": { "type": "number", "minimum": 0, "maximum": 1 },
        "ingested_at": { "type": "string", "format": "date-time" } } } },

    "sentiment": { "type": "object", "additionalProperties": false, "properties": {
      "overall": { "type": "string", "enum": ["positive","neutral","negative"] },
      "score": { "type": "number", "minimum": -1, "maximum": 1 } } },

    "provenance": {
      "type": "object", "required": ["ingest_chain"], "additionalProperties": false, "properties": {
        "ingest_chain": { "type": "array", "minItems": 1, "description": "Append-only audit of every stage.", "items": {
          "type": "object", "required": ["stage","ts","actor"], "additionalProperties": false, "properties": {
            "stage": { "type": "string", "enum": ["ingest","enrich","review","render","publish","correct"] },
            "ts": { "type": "string", "format": "date-time" },
            "actor": { "type": "string", "description": "system | <editor_id>" },
            "note": { "type": "string" } } } },
        "ai_generated_assets": { "type": "array", "items": {
          "type": "object", "required": ["asset_id","type","model","labeled"], "additionalProperties": false, "properties": {
            "asset_id": { "type": "string" },
            "type": { "type": "string", "enum": ["voice","visual","script","subtitle","avatar"] },
            "model": { "type": "string" }, "labeled": { "type": "boolean" } } } } }
    },

    "ranking": { "type": "object", "additionalProperties": false, "properties": {
      "importance": { "type": "number", "minimum": 0, "maximum": 1 },
      "novelty": { "type": "number", "minimum": 0, "maximum": 1 },
      "personalization_potential": { "type": "number", "minimum": 0, "maximum": 1 },
      "monetization_potential": { "type": "number", "minimum": 0, "maximum": 1 },
      "trend_velocity": { "type": "number" }, "trend_acceleration": { "type": "number" } } },

    "renders": { "type": "array", "items": {
      "type": "object", "required": ["render_id","language","platform","state"], "additionalProperties": false, "properties": {
        "render_id": { "type": "string", "format": "uuid" },
        "language": { "type": "string", "description": "BCP-47" },
        "platform": { "type": "string", "enum": ["app","web","shorts","reels","x","whatsapp","telegram","ott"] },
        "aspect_ratio": { "type": "string", "enum": ["9:16","1:1","16:9","4:5"] },
        "script_id": { "type": "string" }, "voice_id": { "type": "string" },
        "video_url": { "type": "string", "format": "uri" }, "subtitle_url": { "type": "string", "format": "uri" },
        "duration_s": { "type": "number", "minimum": 0 },
        "content_credentials": { "type": "string", "description": "C2PA manifest reference." },
        "state": { "type": "string", "enum": ["queued","rendering","ready","published","flagged","failed"] },
        "published_at": { "type": "string", "format": "date-time" } } } },

    "corrections": { "type": "array", "items": {
      "type": "object", "required": ["ts","reason","by"], "additionalProperties": false, "properties": {
        "ts": { "type": "string", "format": "date-time" }, "claim_id": { "type": "string" },
        "old": { "type": "string" }, "new": { "type": "string" },
        "reason": { "type": "string" }, "by": { "type": "string", "description": "Editor id." } } } }
  }
}
```

---

## 2. Invariants (business rules the schema enforces conceptually)

1. **Renders are derived, never authoritative.** A correction to the Story Object flags/re-renders all affected renders.
2. **Provenance is append-only.** `ingest_chain` can grow but entries are never mutated/deleted.
3. **High-risk publishing gate:** a story with `risk_tier = high` cannot reach `status = published` while it has any `claim` with `impact = high` and `status` in `{unverified, disputed}`.
4. **AI assets must be labeled.** Every entry in `ai_generated_assets` has `labeled = true` before publish.
5. **At least one source** is always present; dedup collapses duplicates via `dedup_hash`.

---

## 3. ER Diagram (Mermaid)

```mermaid
erDiagram
    STORY_OBJECT ||--o{ ENTITY_LINK : "mentions"
    STORY_OBJECT ||--o{ CLAIM : "asserts"
    STORY_OBJECT ||--|{ SOURCE_REF : "built_from"
    STORY_OBJECT ||--o{ RENDER : "rendered_as"
    STORY_OBJECT ||--o{ CORRECTION : "corrected_by"
    STORY_OBJECT ||--|{ PROVENANCE_EVENT : "audited_by"
    STORY_OBJECT }o--o| TENANT : "owned_by"
    CLAIM ||--o{ EVIDENCE : "supported_by"
    EVIDENCE }o--|| SOURCE : "cites"
    SOURCE_REF }o--|| SOURCE : "references"
    ENTITY_LINK }o--|| ENTITY : "resolves_to"
    RENDER ||--o{ ENGAGEMENT_EVENT : "measured_by"
    RENDER }o--o| VOICE : "spoken_by"
    SOURCE ||--o{ SOURCE_SCORE_HISTORY : "scored_over_time"

    STORY_OBJECT {
        uuid story_id PK
        string status
        string risk_tier
        string dedup_hash
        string tenant_id FK
        datetime created_at
        datetime updated_at
        json canonical
        json ranking
        json sentiment
    }
    ENTITY {
        string id PK
        string type
        string name
    }
    ENTITY_LINK {
        uuid story_id FK
        string entity_id FK
        string role
        float salience
    }
    CLAIM {
        uuid claim_id PK
        uuid story_id FK
        string text
        float confidence
        string impact
        string status
        string checked_by
    }
    EVIDENCE {
        uuid claim_id FK
        string source_id FK
        string url
        string note
    }
    SOURCE {
        string source_id PK
        string name
        string type
        string original_language
        float confidence_score
    }
    SOURCE_REF {
        uuid story_id FK
        string source_id FK
        datetime ingested_at
    }
    SOURCE_SCORE_HISTORY {
        string source_id FK
        float score
        string reason
        datetime ts
    }
    RENDER {
        uuid render_id PK
        uuid story_id FK
        string language
        string platform
        string aspect_ratio
        string voice_id FK
        string video_url
        string subtitle_url
        float duration_s
        string content_credentials
        string state
        datetime published_at
    }
    VOICE {
        string voice_id PK
        string language
        string name
        string provider
    }
    CORRECTION {
        uuid story_id FK
        uuid claim_id FK
        string old
        string new
        string reason
        string by
        datetime ts
    }
    PROVENANCE_EVENT {
        uuid story_id FK
        string stage
        string actor
        string note
        datetime ts
    }
    ENGAGEMENT_EVENT {
        uuid render_id FK
        string user_id
        string event
        int position_s
        int duration_s
        datetime ts
    }
    TENANT {
        string tenant_id PK
        string name
        json branding
    }
```

---

## 4. Storage mapping (per [TECHNICAL_PLAN.md](../TECHNICAL_PLAN.md))

| Logical entity | Physical store |
|---|---|
| STORY_OBJECT (document) | PostgreSQL JSONB (canonical truth) |
| ENTITY / ENTITY_LINK | Neo4j (or Postgres edges) + KG |
| SOURCE / SOURCE_SCORE_HISTORY | PostgreSQL |
| RENDER / VOICE | PostgreSQL + S3 (media) + CDN |
| PROVENANCE_EVENT | Append-only table (PostgreSQL) + C2PA on assets |
| ENGAGEMENT_EVENT | Stream (Kafka) → ClickHouse/BigQuery |
| Embeddings (for clustering/dedup/search) | Vector DB (pgvector/Qdrant) |

See [openapi.yaml](../api/openapi.yaml) for the API contracts that operate on this model.
