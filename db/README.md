# Database — PostgreSQL Migrations + Neo4j Entity Graph

Implements the [Story Object schema & ER diagram](../docs/schema/STORY_OBJECT.md) following the storage mapping in [TECHNICAL_PLAN.md](../docs/TECHNICAL_PLAN.md).

## Hybrid model (why two stores)

| Concern | Store | Why |
|---|---|---|
| Story Object canonical fields (`canonical`, `ranking`, `sentiment`) | **PostgreSQL JSONB** | Flexible canonical truth; schema can evolve without migrations |
| Sources, claims, evidence, renders, corrections, provenance, engagement | **PostgreSQL relational** | The things we filter, join, aggregate, and enforce invariants on |
| Entities + entity links + follows | **Neo4j** | Graph queries: "all stories mentioning X", co-occurrence, entity-follow |

PostgreSQL stays the **system of record**; Neo4j mirrors `(:Story)-[:MENTIONS]->(:Entity)` edges keyed by `story_id` for fast graph traversal.

## Files
```
db/
  postgres/migrations/
    0001_core.sql            # enums, tables, FKs, indexes, updated_at trigger
    0002_views_and_gates.sql # feed view, completion-rate view, publishing gate + correction triggers
  neo4j/
    schema.cypher            # constraints, indexes, parameterized write/read patterns
```

## What the migrations enforce (Story Object invariants)
- **#1 Correction propagation** — `correction_flags_renders` trigger flags all live/ready renders, sets story `corrected`, and appends a provenance event on every correction insert.
- **#3 High-risk publishing gate** — `story_publishing_gate` trigger blocks `status -> published` for high-risk stories with unverified/disputed high-impact claims.
- **#4 AI assets labeled** — `CHECK (labeled = TRUE)` on `ai_generated_asset`.
- **Provenance append-only** — `provenance_event` is insert-only by convention (no update/delete paths in the app layer).
- **Dedup** — `story.dedup_hash` is `UNIQUE`; duplicates attach extra rows to `story_source` instead of new stories.

## Validation
Both migrations parse against the real PostgreSQL grammar (libpg_query via `pglast`): 39 + 8 statements. To validate locally:
```bash
pip install pglast
python -c "from pglast import parse_sql; print(len(parse_sql(open('db/postgres/migrations/0001_core.sql').read())))"
```

## Apply the migrations
PostgreSQL 14+ (uses `gen_random_uuid()` from `pgcrypto`/core, `GIN jsonb_path_ops`):
```bash
# start a database (example)
docker run -d --name ndvdo-pg -e POSTGRES_PASSWORD=pw -e POSTGRES_DB=ndvdo -p 5432:5432 postgres:16-alpine

# apply in order
psql "postgresql://postgres:pw@localhost:5432/ndvdo" -f db/postgres/migrations/0001_core.sql
psql "postgresql://postgres:pw@localhost:5432/ndvdo" -f db/postgres/migrations/0002_views_and_gates.sql
```

Neo4j 5+:
```bash
docker run -d --name ndvdo-neo4j -e NEO4J_AUTH=neo4j/pw -p 7474:7474 -p 7687:7687 neo4j:5
# then run the constraints/indexes block from db/neo4j/schema.cypher in cypher-shell or Browser
```

## Key tables ↔ ER diagram
| ER entity | Postgres table | Notes |
|---|---|---|
| STORY_OBJECT | `story` | JSONB canonical + typed status/risk columns |
| SOURCE / SOURCE_REF | `source` / `story_source` | many sources → one story (dedup) |
| SOURCE_SCORE_HISTORY | `source_score_history` | confidence learns over time |
| CLAIM / EVIDENCE | `claim` / `evidence` | claim-level confidence + impact + status |
| RENDER / VOICE | `render` / `voice` | derived outputs; never authoritative |
| CORRECTION | `correction` | public log; trigger re-issues renders |
| PROVENANCE_EVENT | `provenance_event` | append-only audit |
| ENGAGEMENT_EVENT | `engagement_event` | MVP store; prod → ClickHouse/BigQuery |
| TENANT | `tenant` | multi-tenant Newsroom OS |
| ENTITY / ENTITY_LINK | Neo4j `(:Entity)`, `[:MENTIONS]` | see `neo4j/schema.cypher` |

> Note: the MVP code scaffold (`mvp/`) uses in-memory stores so it runs with zero infra. These migrations are the production persistence layer the scaffold's `store.py` and `analytics.py` map onto.
