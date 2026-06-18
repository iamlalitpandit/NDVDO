# 2 Min News — Roadmap

> Companion to [PRD.md](./PRD.md), [ARCHITECTURE.md](./ARCHITECTURE.md), [TECHNICAL_PLAN.md](./TECHNICAL_PLAN.md).
> Phased delivery with features, team, infrastructure, AI stack, costs, and risks. Costs are order-of-magnitude planning anchors (India-based), not commitments.

---

## Guiding Principle for Sequencing
Consumer app first as the **data lab + brand**, then flip to **Newsroom OS (B2B)** as the venture-scale, high-margin engine. Optimize for **video completion rate** at every stage — output volume is not progress.

---

## Phase 0 — MVP (0–3 months): *Prove the engine works*

**Objective:** Reliably turn real events into watchable, verified short videos in EN + HI.

**Features**
- Ingest from RSS + a few APIs → Story Object → AI script → TTS voiceover → auto-subtitled vertical video → human approval → publish.
- 2 languages (English, Hindi), ~20–40 videos/day.
- Distribution: simple app/PWA + WhatsApp/Telegram.
- Provenance chain v0; misinformation flagging v0.

**Team (~6)**
- 2 founders, 1–2 ML/backend engineers, 1 full-stack, 1–2 editors (part-time/freelance).

**Infrastructure**
- Cloud baseline + rented GPU inference, streaming bus, object storage, vector DB.

**AI Stack**
- LLM API (scripts/transcreation), Riva/Indic TTS, embeddings (clustering/dedup), off-the-shelf video assembly (FFmpeg/Remotion).

**Cost:** ~$15–40K/month.

**Exit criteria**
- Engine produces watchable verified videos end-to-end.
- **Completion-rate baseline established** (the metric that matters).

**Risks:** "boring/uncanny" video; confusing "it generates" with "people watch." → Make completion rate the success metric, not output count.

---

## Phase 1 — 6 Months: *Prove people watch & retain*

**Objective:** Demonstrate retention and daily habit for a core cohort.

**Features**
- Full consumer app: onboarding, personalized **finite daily brief**, breaking news with verification status, topic/entity follow, **"Story so far"** timelines, local news for 2–3 cities.
- 4–5 languages.
- Misinformation/claim flagging v1; correction management; **analytics feedback loop live**.

**Team (~12–18)**
- Add: ML (ranking/personalization), data engineer, mobile, product, editorial lead, growth.

**Infrastructure**
- Scaled inference, A/B testing infra, recommendation service, robust provenance store.

**AI Stack**
- Fine-tuned/custom ranking + retention models trained on *our own* engagement data; transcreation pipeline; branded TTS voices; manipulated-media detection.

**Cost:** ~$60–120K/month.

**Exit criteria**
- D7 retention + ~3 sessions/day for a core cohort.
- 4–5 languages live with acceptable quality.

**Risks:** retention/CAC reality check; quality at scale; first defamation/misinfo incident. → Legal + correction process ready *before* needed.

---

## Phase 2 — 12 Months: *Prove the moat & open the second business*

**Objective:** Deepen the data/trust moat; launch Newsroom OS pilot.

**Features**
- 8–12 languages; deep local in 10+ cities; full multi-platform syndication (Shorts, Reels, X); OTT pilot.
- **Newsroom OS v1** — offer the pipeline to 1–3 pilot publishers/brands (multi-tenant).
- Sponsored explainers live (first high-margin revenue).

**Team (~30–45)**
- Add: B2B/enterprise eng, sales, BD, trust-and-safety, finance.

**Infrastructure**
- Multi-region; cost-optimized inference (Triton/TensorRT, batching; begin self-hosting/distilled models); compliance/audit logging.

**AI Stack**
- Proprietary retention-optimized generation; source-confidence learning model; C2PA content credentials.

**Cost:** ~$150–350K/month.

**Exit criteria**
- Newsroom OS pilot signed and live.
- Proprietary engagement dataset measurably improving ranking/generation.

**Risks:** spreading thin across consumer + B2B; GPU cost outpacing revenue; trust incident at scale; platform policy changes. → Discipline on margin + scope.

---

## Phase 3 — 24 Months: *Scale the platform business*

**Objective:** Make Newsroom OS + white-label/API the primary revenue; expand markets.

**Features**
- 15+ languages; international expansion (South/SE Asia, MENA, LATAM — same engine, new language packs).
- Mature Newsroom OS + white-label/API as primary revenue; enterprise dashboards.

**Team (~60–120)**
- Real GTM, regional teams, partnerships, robust trust-and-safety.

**Infrastructure**
- Optimized hybrid GPU (own + cloud burst); global CDN; SLA-grade reliability.

**AI Stack**
- Largely proprietary models (ranking/generation/verification) trained on a now-massive proprietary dataset — the moat realized.

**Cost:** ~$400K–1M+/month.

**Exit criteria**
- OS/white-label is the dominant, high-margin revenue line.
- Multi-market presence with the same core engine.

**Risks:** two-business strain (consumer vs. enterprise); margin discipline; regulation; incumbent competitive response. → Clear org separation + shared platform team.

---

## Milestone Summary

| Phase | Timeline | Headline outcome | Languages | Team | ~Cost/mo |
|---|---|---|---|---|---|
| MVP | 0–3 mo | Engine produces verified videos; completion baseline | 2 | ~6 | $15–40K |
| Phase 1 | 6 mo | Retention + daily habit proven | 4–5 | ~12–18 | $60–120K |
| Phase 2 | 12 mo | Data/trust moat + Newsroom OS pilot | 8–12 | ~30–45 | $150–350K |
| Phase 3 | 24 mo | OS/white-label as primary revenue; multi-market | 15+ | ~60–120 | $400K–1M+ |

---

## Cross-Phase Workstreams (run continuously)
1. **Completion-rate optimization** — A/B hooks, voices, pacing, formats by language.
2. **Trust & safety** — provenance, corrections, source scoring, legal readiness.
3. **Proprietary dataset** — instrument per-second engagement from day one.
4. **Cost-per-video** — track and drive down every phase.
5. **Investor/Inception positioning** — maintain the "AI media infrastructure" narrative + the live demo (event → verified video in 3 languages in < 2 min).

---

## Fundraising-Linked Demo (build & maintain from MVP)
Paste a breaking event → system produces a verified, captioned, 90-second vertical video in Hindi, Tamil, and English in under 2 minutes, with a visible provenance/confidence trail. This single demo serves NVIDIA Inception (GPU/multimodal consumption), VCs (infrastructure thesis), and partners.
