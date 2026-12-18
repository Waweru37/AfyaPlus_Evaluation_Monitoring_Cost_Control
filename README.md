# AfyaPlus Evaluation, Monitoring & Cost Control (Week 3 Capstone)

A production observability suite for the AfyaPlus clinical generative layer: automated lexical evaluation (BLEU-4, ROUGE-L, Token F1), LLM-as-a-Judge, clinical quality gates, three-month Evidently AI drift detection, 30-day token cost & routing savings analysis, a FastAPI console with a Prometheus `/metrics` endpoint, and a one-page stakeholder executive summary (`executive_summary.pdf`).

## Repository Structure

| Path | Purpose |
|---|---|
| `evaluation_data.py` | 15 clinical verification questions balanced across USSD (5), Mobile App (5), and Web Portal (5) |
| `evaluator.py` | Offline BLEU-4, ROUGE-1/2/L, and Token F1 metrics |
| `llm.py` / `model_querier.py` | Routes `deepseek-v4.1-flash:free` (Token Harbor) and `nvidia/nemotron-3-ultra-550b-a55b:free` (OpenRouter) |
| `llm_judge.py` | LLM-as-a-Judge scoring correctness, groundedness, relevance, helpfulness, and overall (1–5) |
| `run_evaluation.py` | Phase 1 dual-model evaluation over all 15 questions -> `evaluation/full_evaluation_results.csv` |
| `quality_gate.py` | Phase 1 pass/fail gate assessment -> `quality_gate_log.csv`, `quality_gate_summary.txt` |
| `drift.py` | Phase 2 three-month Evidently AI drift reports (`drift/drift_report_month1-3.html`, `drift_trend.csv`, `drift_alerts.log`) |
| `cost_model.py` / `cost_analysis.py` | Phase 3 30-day cost projections and gate-aware routing savings (`cost/*.csv`) |
| `dashboard.py` | Phase 4 FastAPI console (`/`, `/api/summary`, and Prometheus `/metrics`) |
| `executive_summary.md` / `executive_summary.pdf` | Phase 5 one-page data-backed stakeholder memorandum |

## Setup

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env    # Add TOKENHARBOR_API_KEY and OPENROUTER_API_KEY
```

## Run

```bash
python run_evaluation.py    # Phase 1: 15-question dual-model evaluation (30 rows)
python quality_gate.py      # Phase 1: clinical safety pass/fail log
python drift.py             # Phase 2: 3 monthly Evidently reports + trend + alerts
python cost_analysis.py     # Phase 3: 30-day projections + routing savings
python dashboard.py         # Phase 4: FastAPI console at http://127.0.0.1:8000 (/metrics)
```

## Evaluated Models & Provider Notes

- **Model A:** `deepseek-v4.1-flash:free` via Token Harbor (`TOKENHARBOR_API_KEY`)
- **Model B:** `nvidia/nemotron-3-ultra-550b-a55b:free` via OpenRouter (`OPENROUTER_API_KEY`)
- **Cost Baseline:** Development evaluation ran on free-tier keys (`$0` direct spend); `cost_model.py` models production token economics using commercial reference rates (`$0.27/$1.10` vs `$0.20/$0.60` per 1M tokens, converted at `130 KSH/USD`).
