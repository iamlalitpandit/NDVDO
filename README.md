# NDVDO — 2 Min News

**News Darpan Video Pipeline** — an AI-powered newsroom operating system that turns any event into verified, multilingual, short-form video, with a consumer app ("2 Min News") as the showcase and data flywheel.

> **Positioning:** This is AI media *infrastructure*, not a news company. The consumer app proves the engine and generates a proprietary engagement + provenance dataset (the moat); the **Newsroom OS** (B2B SaaS + API/white-label) is the venture-scale business.

## Core principle
Store news as a language-agnostic, format-agnostic **Story Object**. Every video, post, language, and platform output is a *render* of a Story Object.

## North Star metric
**Video completion rate** (by language and topic). Generating content is easy; making people watch and return is the whole game.

## Planning Docs

| Doc | Purpose |
|---|---|
| [docs/PRD.md](docs/PRD.md) | Product vision, personas, scope, features, requirements, success metrics |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Layered system, Story Object data model, services, data flow |
| [docs/TECHNICAL_PLAN.md](docs/TECHNICAL_PLAN.md) | Tech stack, AI/ML stack, APIs, data stores, cost model, build-vs-buy |
| [docs/ROADMAP.md](docs/ROADMAP.md) | MVP / 6 / 12 / 24-month plans — features, team, infra, costs, risks |
| [docs/schema/STORY_OBJECT.md](docs/schema/STORY_OBJECT.md) | Story Object JSON Schema, invariants, ER diagram, storage mapping |
| [docs/api/openapi.yaml](docs/api/openapi.yaml) | OpenAPI 3.1 contracts — Newsroom OS + consumer app BFF |
| [docs/NVIDIA_INCEPTION.md](docs/NVIDIA_INCEPTION.md) | NVIDIA Inception positioning + 1-page infrastructure pitch |
| [docs/INVESTOR_DECK.md](docs/INVESTOR_DECK.md) | 12-slide investor deck with speaker notes |
| [docs/cost-model/](docs/cost-model/README.md) | Unit economics: cost/video, GPU spend, CAC/LTV, B2B pricing (CSVs) |
| [docs/APP_WIREFLOW.md](docs/APP_WIREFLOW.md) | Consumer app wireflow: onboarding → brief → breaking → story-so-far |
| [db/](db/README.md) | PostgreSQL migrations + Neo4j entity graph (production persistence layer) |

## MVP code scaffold
Runnable pipeline skeleton (ingestion → enrichment → editorial → script → render → publish) with a FastAPI gateway implementing the full OpenAPI surface (routers generated/aligned with `docs/api/openapi.yaml`), an in-memory analytics store, and end-to-end + API tests. See [mvp/README.md](mvp/README.md).
```bash
cd mvp && python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt && python demo.py && python -m pytest -q
```

## System at a glance
```
Ingestion → AI Intelligence (Story Object) → Editorial (trust) → Video Generation → Distribution
                                  ▲                                                   │
                                  └──────────────── Analytics (feedback loop) ────────┘
```
