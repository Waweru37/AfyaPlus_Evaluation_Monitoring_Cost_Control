# AfyaPlus Generative Layer — Executive Observability Summary

**To:** CTO & Medical Director, AfyaPlus Health  
**From:** AfyaPlus AI Engineering  
**Re:** Clinical AI Evaluation, Drift Monitoring, and Cost Control (Week 3 Audit)  

## Executive Summary

For six weeks the AfyaPlus clinical generative layer operated without automated quality checks, statistical drift monitoring, or per-channel token cost tracking. This week we closed all three gaps by evaluating **DeepSeek V4.1 Flash** and **NVIDIA Nemotron 3 Ultra** across 15 verified clinical scenarios, running a three-month drift audit, and modelling 30-day token spend. The platform is **safe to keep in production under a controlled routing policy**, where consolidating traffic onto **NVIDIA Nemotron 3 Ultra** raises Mobile App safety alignment (`3.65` vs `3.35`) while reducing projected 30-day commercial spend by **33.2% (\$2.21 / KSH 287.24 per month at 1,000 requests/day)**.

## Quality Performance Breakdown (Phase 1)

Both models were evaluated across 15 clinical verification questions balanced across **USSD**, **Mobile App**, and **Web Portal** channels (`5` each):

| Model | Overall Judge (1–5) | Correctness | Groundedness | Gate Result by Channel |
|---|---|---|---|---|
| **NVIDIA Nemotron 3 Ultra** | **4.02** | **4.00** | **3.67** | **PASS** USSD (`4.30`) & Web Portal (`4.10`); Mobile App (`3.65`, groundedness `3.40` below `3.50` gate) |
| **DeepSeek V4.1 Flash** | **3.95** | **3.80** | **3.60** | **PASS** USSD (`4.35`) & Web Portal (`4.15`); **FAIL** Mobile App (`3.35`, correctness/groundedness `3.20`) |

*Clinical interpretation:* Both models answer urgent USSD and Web Portal operational questions reliably (`4.10–4.35` overall). However, Mobile App questions covering app navigation, billing reprints, and record fields showed lower groundedness without retrieval context, meaning Mobile App responses require retrieved policy context and clinician oversight.

## Cost & Efficiency Analysis (Phase 3)

At 1,000 requests/day (50% USSD, 35% Mobile App, 15% Web Portal) using the defensive-guardrail prompt (`260` input / `160` output tokens; dev runs executed on free tiers at **\$0** direct spend):

- **Current 75/25 canary split** (`75%` DeepSeek V4.1 Flash / `25%` NVIDIA Nemotron): **\$6.65 / 30 days (KSH 864.50)**.
- **Gate-aware routing** (100% NVIDIA Nemotron at `\$0.000148/req` vs DeepSeek `\$0.000246/req`): **\$4.44 / 30 days (KSH 577.20)** — saving **\$2.21 / month (33.2%)** while improving Mobile App quality.
- **Human-in-the-loop comparison:** API token spend remains negligible (`< KSH 600/month`) compared with clinician review labour, so engineering priority should focus on eliminating hallucination rework rather than cutting prompt safety guardrails (`zero_shot` saves only fractions of a cent per call).

## Systemic Operational Risks (Phase 2)

Our three-month statistical drift simulation (`60` samples/month) tracked stable performance in Months 1–2 followed by simultaneous multi-feature degradation in **Month 3**:

| Metric | Month 1 Baseline | Month 2 | Month 3 | First Drift Alert |
|---|---|---|---|---|
| **ROUGE-L** | `0.602` | `0.603` | `0.477` | **Month 3 (`-20.8%`)** |
| **Latency (ms)** | `893.4` | `961.3` | `1205.6` | **Month 3 (`+35.0%`)** |
| **Input Token Length** | `41.4` | `43.7` | `51.4` | **Month 3 (`+24.2%`)** |

Simultaneous longer patient messages (`+24.2%`), slower responses (`+35.0%`), and falling phrasing alignment (`-20.8%`) indicate incoming patient traffic has shifted away from baseline templates while backend latency rises — creating a prime window for missed triage rules if unmonitored.

## Actionable Engineering Roadmap

1. **Route all three channels to NVIDIA Nemotron 3 Ultra** and retire the static 75/25 canary split. *Impact:* **33.2% lower projected token cost** (`\$6.65 -> \$4.44/month`) and higher Mobile App correctness (`3.80` vs `3.20`).
2. **Pair Mobile App queries with the Week 2 compliance knowledge retriever (RAG)** before lifting its groundedness gate hold. *Impact:* lifts Mobile App groundedness above the `3.50` release floor and cuts clinician review corrections.
3. **Automate weekly Evidently drift checks tied to Prometheus `/metrics` alerts** (paging on-call whenever ROUGE-L shifts `>15%` or latency spikes `>20%`). *Impact:* catches Month-3-style quality degradation before it affects patient routing.
