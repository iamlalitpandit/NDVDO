# 2 Min News — Product Requirements Document (PRD)

> **Codename:** NDVDO (News Darpan Video Pipeline)
> **Owner:** Neelverse Studios
> **Status:** Draft v1.0 — for product design & system planning
> **One-liner:** An AI-powered newsroom operating system that turns any event into verified, multilingual, short-form video — with a consumer app ("2 Min News") as the showcase and data flywheel.

---

## 1. Vision & Strategy

### 1.1 Product Vision
2 Min News is **both** a consumer product and a newsroom infrastructure platform, sequenced deliberately:

- **Consumer app** = brand, distribution, and proprietary engagement data (the flywheel).
- **Newsroom OS** = the defensible, high-margin, venture-scale business (B2B SaaS + API/white-label).

> The app proves the engine works at scale and generates proprietary "what makes short news watchable" data. That data makes the OS smarter, which we then license.

### 1.2 Core Strategic Principle
Store news as **language-agnostic, format-agnostic structured "Story Objects."** Every video, post, language, and platform output is a *render* of a Story Object. This single decision enables every downstream capability and moat.

### 1.3 North Star Metric
**Video completion rate** (% of viewers who watch a story to the end), segmented by language and topic. Generating content is easy; making people watch and return is the entire game.

### 1.4 Supporting Metrics (input metrics)
- D1 / D7 / D30 retention
- Sessions per user per day (target: 3+)
- Time-to-publish for a breaking story (target: < 2 min ingest→publish for low-risk)
- Stories rendered per language per day
- Correction rate & time-to-correction
- CAC / LTV (later stage)

---

## 2. Problem Statement

1. Attention has shifted to short, vertical video; legacy news cannot adapt fast or cheaply enough.
2. Trust in news has collapsed, especially among Gen Z; AI is flooding the zone with unverified synthetic content.
3. Quality short-form news in regional languages is dramatically underserved — producing human video in 15 languages is economically impossible, but nearly free with AI.
4. Creators produce engaging news but lack verification, scale, and infrastructure.

**The white space nobody owns:** *Trusted + Verified + Short-form Video + Deep Regional Language + Real-time + Contextual.*

---

## 3. Goals & Non-Goals

### 3.1 Goals
- Deliver verified, contextual 60–120s news videos in multiple languages.
- Build an AI production pipeline: ingest → understand → generate script → generate video → human review → distribute.
- Make the consumer app a daily habit (3+ opens/day) through utility, not addiction mechanics.
- Build a proprietary engagement + provenance dataset that compounds into a moat.
- Lay groundwork for the Newsroom OS (B2B) from the same core engine.

### 3.2 Non-Goals (for v1)
- Not a generic infinite-scroll entertainment feed.
- Not a pure aggregator (we produce structured news, not just link cards).
- Not fully autonomous publishing for high-risk topics (humans stay in the loop).
- Not building our own foundation models in v1 (use APIs / open models; optimize later).

---

## 4. Target Users & Personas

| Persona | Description | Core need |
|---|---|---|
| **Gen Z Skimmer (consumer)** | 18–28, mobile-first, multilingual, distrusts legacy media | Fast, visual, trustworthy "why it matters" news that respects time |
| **Regional Language User (consumer)** | Tier 2/3, consumes in Hindi/Marathi/Tamil/etc. | Quality video news in their language, local relevance |
| **Busy Professional (consumer)** | 28–45, time-poor | A finite daily brief + breaking alerts, catch-up on ongoing stories |
| **Editor / Fact-checker (internal)** | Newsroom staff | Efficient review, fact-check, correction tooling |
| **Publisher / Broadcaster (B2B, later)** | Media co, telco, brand | Produce branded multilingual short video at scale via OS/API |

---

## 5. Product Scope by Phase

| Capability | MVP | 6 mo | 12 mo | 24 mo |
|---|---|---|---|---|
| Ingestion (RSS + APIs) | ✅ | ✅ | ✅ | ✅ |
| Story Object + clustering/dedup | ✅ | ✅ | ✅ | ✅ |
| AI script + TTS + subtitles + render | ✅ | ✅ | ✅ | ✅ |
| Languages | 2 (EN, HI) | 4–5 | 8–12 | 15+ |
| Human editorial review | ✅ (manual) | ✅ (tiered) | ✅ | ✅ |
| Consumer app (finite brief, breaking) | basic PWA | full app | full app | full app |
| Personalization / recommendation | — | v1 | v2 | v2+ |
| Topic/entity follow + "Story so far" | — | ✅ | ✅ | ✅ |
| Local news | — | 2–3 cities | 10+ cities | wide |
| Misinformation / provenance | flagging v0 | v1 | C2PA + learning | mature |
| Distribution to WA/TG/Shorts/Reels | WA/TG | + Shorts/Reels | + OTT | global |
| Newsroom OS (B2B) | — | — | pilot | primary revenue |

---

## 6. Functional Requirements (Consumer App)

### 6.1 Onboarding
- < 30s: choose language(s) → tap 5–8 topics → set location.
- Show a great first video **before** requiring registration (no friction wall).

### 6.2 Feed Architecture
- Vertical, full-screen, swipe.
- **"Daily Brief that ends"** model: a finite ranked set (e.g., "Your 2 Min News — 8 stories"). Closure drives return visits.
- Optional infinite "Explore" mode.
- **Editorial importance floor:** everyone sees genuinely major stories regardless of personalization (no filter bubble on big news).

### 6.3 Breaking News
- Distinct visual treatment + push.
- **Visible verification/confidence status** that updates as the story firms up.

### 6.4 Personalization
- Follow topics and **entities** (person, team, company, place). Get a video when a followed entity is in the news.
- "More / less like this."

### 6.5 Notifications
- Default ≤ 2–3/day: morning brief, evening wrap, breaking opt-in. Over-notification is a churn driver — discipline is a feature.

### 6.6 Search & Archive
- Search by entity/topic.
- **"Story so far"** timeline auto-assembled from Story Object history — catch up on any ongoing story in 2 minutes (key retention feature).

### 6.7 Explainers
- Evergreen "why this matters" deep-context videos, separate from breaking; high shareability (organic growth engine).

### 6.8 Local News
- Geo-based feed; underserved, defensible, hard for global platforms.

---

## 7. Functional Requirements (Newsroom / Editorial)

- **Tiered human-in-the-loop:** auto-publish low-risk (scores, weather); mandatory human approval for high-risk (politics, communal, health, finance). Routing is risk-scored automatically.
- **Fact-check workflow:** claim-level sign-off with linked evidence.
- **Source confidence scoring:** learns over time; corrected sources lose score.
- **Correction management:** correcting a Story Object flags/re-renders all downstream videos/posts; maintains a public correction log.
- **Provenance chain:** immutable from first byte of ingestion.

---

## 8. Non-Functional Requirements

| Area | Requirement |
|---|---|
| **Performance** | Low-risk story ingest→publish < 2 min; app feed load < 1s; video start < 1s |
| **Scalability** | Handle 10k+ rendered videos/day across 15 languages at 24-mo scale |
| **Reliability** | 99.9% app uptime; pipeline retries & dead-letter queues |
| **Trust/Safety** | Provenance on every asset; AI-generated visuals labeled; correction SLA |
| **Compliance** | Defamation/IT/election-rule guardrails; audit logging; data retention policy |
| **Cost** | GPU inference cost per video tracked as a first-class metric; batching & optimization |
| **Localization** | Transcreation (idiomatic regeneration per language), not literal translation |
| **Security** | Auth, role-based editorial access, signed media URLs, PII handling |

---

## 9. Key Risks (product-level)
1. AI video looks "boring/uncanny" → low completion → everything fails. Mitigation: relentless A/B on hooks, voices, pacing; completion as North Star.
2. One hallucinated fact / fabricated visual / defamation = brand death. Mitigation: tiered human review, provenance, fast corrections, legal process before scale.
3. Distribution dependence on platforms. Mitigation: convert to owned channels (app, WA/TG lists).
4. GPU cost scaling faster than revenue. Mitigation: cost-per-video tracking, batching, distilled/self-hosted models later.
5. Running two businesses (consumer + B2B) too early. Mitigation: sequence — consumer first, OS as a pilot at 12 mo.

---

## 10. Success Criteria
- **MVP:** Engine reliably produces watchable verified videos in EN+HI; completion rate baseline established.
- **6 mo:** Demonstrable D7 retention + 3 sessions/day for a core cohort; 4–5 languages live.
- **12 mo:** Newsroom OS pilot signed; proprietary engagement dataset driving ranking/generation.
- **24 mo:** OS/white-label as primary revenue; 15+ languages; multi-market.

---

*See also: [ARCHITECTURE.md](./ARCHITECTURE.md), [TECHNICAL_PLAN.md](./TECHNICAL_PLAN.md), [ROADMAP.md](./ROADMAP.md).*
