# Unit Economics & Cost Model

> **All figures are order-of-magnitude planning assumptions, not commitments.** They are designed to be edited. Open the CSVs in any spreadsheet (Google Sheets / Excel) and adjust the assumptions to your real quotes. The point is the *structure* and the *levers*, not the exact numbers.

## Files
| File | What it models |
|---|---|
| [unit_economics_per_video.csv](./unit_economics_per_video.csv) | Cost to produce one rendered video (1 language × 1 platform), API-phase vs optimized-phase |
| [monthly_costs_by_phase.csv](./monthly_costs_by_phase.csv) | Total monthly cost across MVP / 6 / 12 / 24-month phases |
| [cac_ltv.csv](./cac_ltv.csv) | Consumer CAC, retention, ARPU, LTV, LTV:CAC (conservative/base/optimistic) |
| [b2b_pricing.csv](./b2b_pricing.csv) | Newsroom OS pricing tiers + gross margins |

---

## 1. Cost per video — the metric to obsess over

Two regimes:
- **API phase (early):** ~**$0.52** per rendered video. Dominated by managed TTS (~$0.25) and editorial review (~$0.12).
- **Optimized phase (later):** ~**$0.14** per rendered video, after self-hosting TTS (Riva), batched GPU render (TensorRT/NVENC), and distilled LLMs.

> **A story fans out into N languages × M platforms.** A single story rendered into 10 languages × 2 platforms = 20 videos. So "cost per story" = cost-per-video × renders-per-story. This fan-out is both the cost driver *and* the moat (multilingual reach at near-zero marginal human cost).

**Biggest cost-down levers (in order):**
1. Self-host TTS (Riva) — biggest single saving.
2. Distill/self-host the LLM for script + transcreation.
3. Batched GPU render (Triton dynamic batching, NVENC) + spot/preemptible GPUs for non-realtime jobs.
4. Cache transcreations & reuse B-roll; template renders over bespoke generation.
5. Keep human review scoped to medium/high-risk only (risk-tier routing).

---

## 2. Monthly cost by phase

| Phase | Renders/day | Cost/render | ~Total/month |
|---|---|---|---|
| MVP (0–3 mo) | 120 | $0.52 | ~$20K |
| Phase 1 (6 mo) | 640 | $0.45 | ~$84K |
| Phase 2 (12 mo) | 2,400 | $0.30 | ~$242K |
| Phase 3 (24 mo) | 8,000 | $0.14 | ~$634K |

Note the **inversion**: as volume grows, cost-per-render *falls* (optimization) even as total spend rises. Track cost-per-render as a first-class metric so this curve actually bends down.

---

## 3. Consumer unit economics (the hard part)

| Scenario | CAC | LTV | LTV:CAC |
|---|---|---|---|
| Conservative | $1.20 | $0.32 | **0.27** (unviable on ads alone) |
| Base | $0.70 | $1.35 | **1.93** (marginal) |
| Optimistic | $0.35 | $5.40 | **15.4** (strong) |

**Honest read:** consumer-ad-only economics are **fragile to negative** unless you (a) drive CAC down hard via WhatsApp/Telegram + organic sharing, and (b) push retention up via the finite brief, "story so far," and entity-follow. **Sponsored explainers + the B2B Newsroom OS are what make the blended economics work.** Do not bet the company on consumer ads alone.

---

## 4. B2B Newsroom OS economics (the venture-scale engine)

| Tier | Price/mo | Gross margin |
|---|---|---|
| Starter | $2K | ~70% |
| Growth | $8K | ~75% |
| Scale | $30K | ~80% |
| Enterprise/White-label | $100K | ~82% |
| API metered | usage | ~78% |

High gross margins (70–82%) because the same engine serves all tenants and marginal cost per render is low and falling. **This is where the profitable, defensible business lives** — the consumer app proves it and feeds it data.

---

## 5. How to use this model
1. Replace the per-component costs in `unit_economics_per_video.csv` with **real vendor quotes** (LLM, TTS, GPU/hr).
2. Set your actual **renders-per-story** fan-out (languages × platforms) in `monthly_costs_by_phase.csv`.
3. Pressure-test consumer viability in `cac_ltv.csv` — if LTV:CAC < 3 on ads alone, lean harder on B2B + sponsored content.
4. Use `b2b_pricing.csv` to model the revenue line that actually drives profitability.
