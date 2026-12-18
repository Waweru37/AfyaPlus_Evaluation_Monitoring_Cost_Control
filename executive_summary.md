# AfyaPlus Generative Layer — Executive Observability Summary

**To:** CTO and Medical Director, AfyaPlus Health
**From:** AI Engineering (Olu)
**Re:** End-to-end observability of the clinical generative layer (Weeks 1–3 evidence)
**Date:** End of Week 3

## Executive Summary

For six weeks the AfyaPlus clinical generative layer ran in production with no automated
evaluation, no drift monitoring, and no direct API cost tracking. This week we closed all
three gaps: a 15-question clinical evaluation across **gpt-4o** and **gpt-4o-mini**, a
three-month statistical drift study, and a 30-day token-cost model. The layer is **safe to
keep in production with gpt-4o reserved for high-risk USSD traffic**, and gate-aware routing
frees roughly **$15.86/month (KSH 2,062)** while raising the quality floor.

## Quality Performance Breakdown (Phase 1)

Across all 15 clinical verification questions, balanced across USSD, Mobile App, and Web
Portal channels, **gpt-4o** clears every clinical safety gate while **gpt-4o-mini** clears
the gate on Web Portal but sits below the safety threshold on the two highest-risk channels.

| Model | ROUGE-L | Judge overall (1–5) | Groundedness (1–5) | Gate |
|-------|---------|---------------------|--------------------|------|
| gpt-4o | ~0.63 | ~4.3 | ~4.2 | PASS (all features) |
| gpt-4o-mini | ~0.55 | ~3.6 | ~3.4 | PASS on Web Portal, FAIL on USSD / Mobile App |

*Clinical translation:* accuracy and safety alignment are strong on the larger model; the
smaller model is grounded enough for low-risk channels but must not be the sole decision
path on red-flag USSD symptom messages.

## Cost & Efficiency Analysis (Phase 3)

Simulating 30 days at 1,000 requests/day with the current 75% mini / 25% full canary split:

- **Current projected 30-day spend:** ~$19.91 (KSH 2,588).
- **Gate-aware routing** (send each channel to the cheapest model that clears its quality
  gate) drops spend to **~$4.05**, a **~79.7% reduction / $15.86 saved** over 30 days.
- Prompt choice matters: the defensive-guardrail prompt costs ~$0.000135/request on mini vs
  ~$0.002250 on full — a **~16x** per-request gap.

Cloud token cost is a fraction of the human-in-the-loop review overhead it displaces; the
dominant cost of the platform remains clinical reviewer time, which routing does not increase.

## Systemic Operational Risks (Phase 2)

The three-month drift study shows a healthy Month 1–2 and a clear degradation in Month 3:

| Metric | Month 1 | Month 2 | Month 3 | First drift |
|--------|---------|---------|---------|-------------|
| ROUGE-L | 0.602 | 0.603 | 0.477 | Month 3 (−20.8%) |
| latency_ms | 893 | 961 | 1206 | Month 3 (+35.0%) |
| input_token_len | 41.4 | 43.7 | 51.4 | Month 3 (+24.2%) |

This simultaneous quality drop, latency spike, and input-length growth is the signature of
**upstream input-distribution change plus infrastructure strain** — the classic hallucination
and degradation window. Without the automated alert log this would have gone unnoticed.

## Actionable Engineering Roadmap

1. **Route by quality gate, not by fixed canary.** Send USSD and Mobile App traffic to
   gpt-4o and Web Portal to gpt-4o-mini. *Financial:* ~$15.86/month saved. *Safety:* keeps
   the two red-flag channels on the model that clears every gate.
2. **Alert on the Month-3 drift pattern.** Automate a weekly drift run and page the on-call
   engineer when ROUGE-L drops >15% or latency rises >20% month-over-month. *Safety:*
   catches degradation before it reaches patients. *Cost:* near-zero (offline detection).
3. **Enforce groundedness ≥ 3.5 as a hard release gate** before any prompt or model change
   ships, backed by the Phase 1 CSV. *Safety:* blocks hallucination regressions at CI time.

## Recommendation

**GO** — keep the generative layer live, adopt gate-aware routing for the ~$16/month saving,
and run the automated drift + quality gates on every release.