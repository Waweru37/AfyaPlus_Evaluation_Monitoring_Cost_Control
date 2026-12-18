# AfyaPlus AI Capstone — Week 3
## Evaluation, Monitoring & Cost Control

A self-contained capstone consolidating Week 3: automated metrics (BLEU-4,
ROUGE-L, Token F1), LLM-as-a-Judge, a quality-gate assessment, three-month
statistical drift detection (Evidently AI), a 30-day token cost model with
gate-aware routing savings, and a FastAPI observability dashboard with a
Prometheus `/metrics` endpoint — plus a one-page executive summary.

### What's inside

| File | Purpose |
|------|---------|
| `evaluator.py` | BLEU-4, ROUGE-1/2/L, Token F1 (fully offline, no API) |
| `evaluation_data.py` | 15-question held-out dataset balanced across USSD / Mobile App / Web Portal |
| `llm.py` | LangChain model builder (Token Harbor / OpenRouter) |
| `model_querier.py` | Query a specific model (gpt-4o-mini / gpt-4o) for a hypothesis |
| `llm_judge.py` | LLM-as-a-Judge scoring (correctness, groundedness, relevance, helpfulness) |
| `run_evaluation.py` | Phase 1 loop over BOTH models → `full_evaluation_results.csv` (+ `evaluation/`) |
| `quality_gate.py` | Phase 1 quality-gate pass/fail log (`quality_gate_log.csv`) |
| `drift.py` | Phase 2 three-month Evidently drift reports + `drift/drift_trend.csv` + `drift/drift_alerts.log` |
| `cost_model.py` | Per-model token pricing in USD and KSH |
| `cost_analysis.py` | Phase 3 30-day projections, cost-per-request, gate-aware savings (`cost/`) |
| `dashboard.py` | Phase 4 FastAPI observability console (4 sections + Prometheus `/metrics`) |
| `executive_summary.md` | Phase 5 one-page stakeholder memorandum |
| `perplexity_lab.py` | GPT-2 perplexity as an anomaly/quality signal |

### Deliverable folders

- `evaluation/` — evaluation scripts output + `full_evaluation_results.csv`
- `drift/` — `drift_report_month1-3.html`, `drift_trend.csv`, `drift_alerts.log`
- `cost/` — `cost_30day_projections.csv`, `cost_per_request.csv`, `savings_analysis.csv`
- `dashboard/` — `dashboard.py` FastAPI console

### Setup

```bash
cd capstone-week3
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

### Run

```bash
python evaluator.py            # offline metrics demo
python run_evaluation.py       # Phase 1: full evaluation of both models (needs a provider key)
python quality_gate.py         # Phase 1: pass/fail log against clinical thresholds
python drift.py                # Phase 2: 3 monthly drift reports + trend + alerts
python cost_analysis.py        # Phase 3: 30-day projections + savings
python dashboard.py            # Phase 4: dashboard at http://127.0.0.1:8000  (/metrics for Prometheus)
```

### Provider

**Token Harbor (DeepSeek V4.1 Flash)** to avoid rate limits; falls back to
**OpenRouter**. See `llm.py`.