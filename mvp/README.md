# NDVDO MVP Scaffold

Runnable skeleton of the AI newsroom pipeline:

```
ingestion -> enrichment -> editorial -> script -> render -> publish
```

All AI providers (LLM, TTS, video render) are **deterministic offline stubs** — no API keys or GPUs needed. Swapping in real providers (foundation LLM, NVIDIA Riva TTS, FFmpeg/GPU renderer) is a localized change behind the interfaces in `ndvdo/providers.py`.

## Layout
```
mvp/
  ndvdo/
    models.py        # Pydantic Story Object (mirrors docs/schema/STORY_OBJECT.md)
    bus.py           # in-memory pub/sub (stands in for Kafka/Pulsar)
    store.py         # in-memory story store (stands in for PostgreSQL JSONB)
    providers.py     # LLM / TTS / renderer stubs
    config.py        # languages, platforms, demo flags
    pipeline.py      # wires the stages onto the bus
    api.py           # FastAPI gateway (slice of docs/api/openapi.yaml)
    services/
      ingestion.py   # normalize + dedup + provenance + create Story Object
      enrichment.py  # NER, claims, sentiment, ranking, risk scoring
      editorial.py   # risk routing + human-review gate + publishing gate
      script.py      # transcreated short-form scripts per language
      render.py      # TTS + video render + content credentials
      publish.py     # distribution to platforms
  tests/test_pipeline.py
  demo.py            # end-to-end demo
  requirements.txt
```

## Quickstart
```bash
cd mvp
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

# Run the end-to-end demo
python demo.py

# Run tests
python -m pytest -q

# Run the API
uvicorn ndvdo.api:app --reload
# then:
#   curl -X POST localhost:8000/v1/ingest/events -H 'content-type: application/json' \
#     -d '{"source":{"source_id":"s1","name":"PTI","type":"newswire","confidence_score":0.85},
#          "title":"Metro Line Opens","body":"The new metro line opened today connecting the airport to downtown."}'
#   curl localhost:8000/app/v1/feed/brief?language=en
```

## What the demo proves
- Ingest → enrich → route → script → render → publish runs end-to-end.
- **Dedup**: identical events from different sources merge into one Story Object (multiple sources).
- **Risk routing**: election/court keywords mark a story `high` risk → human-review gate (auto-approved in demo).
- **Publishing gate**: high-risk story only publishes after high-impact claims are verified.
- **Provenance**: every stage is logged; all AI assets are labeled; renders carry C2PA-style content credentials.
- **Multilingual**: each story renders to EN + HI across app + WhatsApp (configurable in `config.py`).

## Mapping to the architecture
This scaffold implements a thin vertical slice of every layer in [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md), against the [Story Object](../docs/schema/STORY_OBJECT.md) and a subset of [openapi.yaml](../docs/api/openapi.yaml). It is intentionally lean: in-memory bus/store, stub models, no persistence. The seams (bus topics, provider interfaces, store API) are where production components plug in.
