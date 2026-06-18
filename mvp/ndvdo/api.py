"""FastAPI gateway for the MVP scaffold.

Implements the OpenAPI contract (docs/api/openapi.yaml) via two routers:
  - newsroom  (/v1/*)      : ingestion, stories, editorial, renders, distribution, sources, analytics
  - consumer  (/app/v1/*)  : onboarding, feed/brief, explore, breaking, follow, timeline, search, events

Request/response shapes mirror the spec; reference models generated from the same
spec live in ndvdo/generated/schemas.py. Everything is wired to the in-memory
store + the event-bus pipeline (ingestion -> ... -> publish).
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from .pipeline import wire_pipeline
from .routers import consumer, newsroom
from .store import store


@asynccontextmanager
async def lifespan(app: FastAPI):
    wire_pipeline()
    yield


app = FastAPI(
    title="NDVDO / 2 Min News API",
    version="0.1.0",
    description="AI Newsroom OS + consumer app BFF. See docs/api/openapi.yaml.",
    lifespan=lifespan,
)

app.include_router(newsroom.router)
app.include_router(consumer.router)


@app.get("/healthz", tags=["meta"])
async def healthz() -> dict:
    return {"status": "ok", "stories": len(store.all())}
