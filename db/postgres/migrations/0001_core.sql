-- =====================================================================
-- NDVDO / 2 Min News — core schema (PostgreSQL)
-- Maps the Story Object (docs/schema/STORY_OBJECT.md) + ER diagram.
--
-- Hybrid model (per docs/TECHNICAL_PLAN.md storage mapping):
--   * stories.canonical / ranking / sentiment  -> JSONB (canonical truth, flexible)
--   * sources / claims / renders / corrections / provenance / engagement -> relational
--     (the things we filter, join, and aggregate on)
--   * entities + entity links -> Neo4j (see db/neo4j/schema.cypher)
-- =====================================================================

BEGIN;

-- --------------------------- enums ---------------------------
CREATE TYPE story_status AS ENUM
    ('draft', 'in_review', 'approved', 'published', 'corrected', 'retracted');

CREATE TYPE risk_tier AS ENUM ('low', 'medium', 'high');

CREATE TYPE render_state AS ENUM
    ('queued', 'rendering', 'ready', 'published', 'flagged', 'failed');

CREATE TYPE source_type AS ENUM
    ('rss', 'newswire', 'reporter', 'social', 'gov', 'press_release', 'dataset');

CREATE TYPE claim_status AS ENUM ('unverified', 'verified', 'disputed', 'false');
CREATE TYPE impact_level AS ENUM ('low', 'medium', 'high');
CREATE TYPE provenance_stage AS ENUM
    ('ingest', 'enrich', 'review', 'render', 'publish', 'correct');

-- --------------------------- updated_at trigger ---------------------------
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- --------------------------- tenants (Newsroom OS) ---------------------------
CREATE TABLE tenant (
    tenant_id   TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    branding    JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- --------------------------- sources ---------------------------
CREATE TABLE source (
    source_id          TEXT PRIMARY KEY,
    name               TEXT NOT NULL,
    url                TEXT,
    type               source_type NOT NULL DEFAULT 'rss',
    original_language  TEXT NOT NULL DEFAULT 'en',   -- BCP-47
    confidence_score   NUMERIC(4,3) NOT NULL DEFAULT 0.500
        CHECK (confidence_score >= 0 AND confidence_score <= 1),
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Source confidence learns over time (corrected sources decay).
CREATE TABLE source_score_history (
    id          BIGSERIAL PRIMARY KEY,
    source_id   TEXT NOT NULL REFERENCES source(source_id) ON DELETE CASCADE,
    score       NUMERIC(4,3) NOT NULL,
    reason      TEXT,
    ts          TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- --------------------------- stories ---------------------------
CREATE TABLE story (
    story_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    status      story_status NOT NULL DEFAULT 'draft',
    risk_tier   risk_tier   NOT NULL DEFAULT 'low',
    dedup_hash  TEXT UNIQUE,
    tenant_id   TEXT REFERENCES tenant(tenant_id) ON DELETE SET NULL,
    -- canonical/ranking/sentiment kept as JSONB (flexible canonical truth)
    canonical   JSONB NOT NULL,
    ranking     JSONB NOT NULL DEFAULT '{}'::jsonb,
    sentiment   JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TRIGGER story_set_updated_at
    BEFORE UPDATE ON story
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Many sources can build one story (dedup merges duplicates).
CREATE TABLE story_source (
    story_id     UUID NOT NULL REFERENCES story(story_id) ON DELETE CASCADE,
    source_id    TEXT NOT NULL REFERENCES source(source_id) ON DELETE CASCADE,
    ingested_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (story_id, source_id)
);

-- --------------------------- claims + evidence ---------------------------
CREATE TABLE claim (
    claim_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    story_id    UUID NOT NULL REFERENCES story(story_id) ON DELETE CASCADE,
    text        TEXT NOT NULL,
    confidence  NUMERIC(4,3) NOT NULL DEFAULT 0
        CHECK (confidence >= 0 AND confidence <= 1),
    impact      impact_level NOT NULL DEFAULT 'low',
    status      claim_status NOT NULL DEFAULT 'unverified',
    checked_by  TEXT
);

CREATE TABLE evidence (
    id          BIGSERIAL PRIMARY KEY,
    claim_id    UUID NOT NULL REFERENCES claim(claim_id) ON DELETE CASCADE,
    source_id   TEXT REFERENCES source(source_id) ON DELETE SET NULL,
    url         TEXT,
    note        TEXT
);

-- --------------------------- voices + renders ---------------------------
CREATE TABLE voice (
    voice_id    TEXT PRIMARY KEY,
    language    TEXT NOT NULL,
    name        TEXT NOT NULL,
    provider    TEXT NOT NULL DEFAULT 'riva'
);

CREATE TABLE render (
    render_id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    story_id            UUID NOT NULL REFERENCES story(story_id) ON DELETE CASCADE,
    language            TEXT NOT NULL,                 -- BCP-47
    platform            TEXT NOT NULL,                 -- app|web|shorts|reels|x|whatsapp|telegram|ott
    aspect_ratio        TEXT NOT NULL DEFAULT '9:16',
    script_id           TEXT,
    voice_id            TEXT REFERENCES voice(voice_id) ON DELETE SET NULL,
    video_url           TEXT,
    subtitle_url        TEXT,
    duration_s          NUMERIC(6,1) NOT NULL DEFAULT 0,
    content_credentials TEXT,                          -- C2PA manifest reference
    state               render_state NOT NULL DEFAULT 'queued',
    published_at        TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- --------------------------- corrections (public log) ---------------------------
CREATE TABLE correction (
    id          BIGSERIAL PRIMARY KEY,
    story_id    UUID NOT NULL REFERENCES story(story_id) ON DELETE CASCADE,
    claim_id    UUID REFERENCES claim(claim_id) ON DELETE SET NULL,
    old_text    TEXT,
    new_text    TEXT,
    reason      TEXT NOT NULL,
    by_editor   TEXT NOT NULL,
    ts          TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- --------------------------- provenance (append-only) ---------------------------
CREATE TABLE provenance_event (
    id          BIGSERIAL PRIMARY KEY,
    story_id    UUID NOT NULL REFERENCES story(story_id) ON DELETE CASCADE,
    stage       provenance_stage NOT NULL,
    actor       TEXT NOT NULL DEFAULT 'system',        -- system | <editor_id>
    note        TEXT,
    ts          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE ai_generated_asset (
    asset_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    story_id    UUID NOT NULL REFERENCES story(story_id) ON DELETE CASCADE,
    type        TEXT NOT NULL,                          -- voice|visual|script|subtitle|avatar
    model       TEXT NOT NULL,
    labeled     BOOLEAN NOT NULL DEFAULT TRUE
);

-- Invariant #4: every AI asset must be labeled.
ALTER TABLE ai_generated_asset
    ADD CONSTRAINT ai_asset_must_be_labeled CHECK (labeled = TRUE);

-- --------------------------- engagement (MVP; prod -> ClickHouse) ---------------------------
CREATE TABLE engagement_event (
    id           BIGSERIAL PRIMARY KEY,
    render_id    UUID REFERENCES render(render_id) ON DELETE CASCADE,
    story_id     UUID REFERENCES story(story_id) ON DELETE CASCADE,
    user_id      TEXT,
    session_id   TEXT,
    event        TEXT NOT NULL,        -- view_start|view_progress|view_complete|swipe|share|follow
    language     TEXT,
    position_s   INTEGER,
    duration_s   INTEGER,
    context      JSONB,
    ts           TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- --------------------------- indexes ---------------------------
CREATE INDEX idx_story_status       ON story(status);
CREATE INDEX idx_story_risk         ON story(risk_tier);
CREATE INDEX idx_story_created      ON story(created_at DESC);
CREATE INDEX idx_story_tenant       ON story(tenant_id);
-- query canonical JSONB (e.g. category, geo)
CREATE INDEX idx_story_canonical_gin ON story USING GIN (canonical jsonb_path_ops);

CREATE INDEX idx_claim_story        ON claim(story_id);
CREATE INDEX idx_render_story       ON render(story_id);
CREATE INDEX idx_render_state       ON render(state);
CREATE INDEX idx_render_lang_plat   ON render(language, platform);
CREATE INDEX idx_prov_story         ON provenance_event(story_id, ts);
CREATE INDEX idx_corr_story         ON correction(story_id, ts);
CREATE INDEX idx_eng_render         ON engagement_event(render_id);
CREATE INDEX idx_eng_story_ts       ON engagement_event(story_id, ts);
CREATE INDEX idx_src_hist           ON source_score_history(source_id, ts DESC);

COMMIT;
