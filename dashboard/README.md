# /dashboard — FastAPI Observability Console (Phase 4)

The dashboard app is defined in `../dashboard.py`. This folder provides the
launch entry point and instructions required by the Week 3 deliverables.

## Launch

```bash
cd AfyaPlus_Evaluation_Monitoring_Cost_Control
pip install -r requirements.txt      # fastapi, uvicorn
python dashboard/launch.py           # serves on http://127.0.0.1:8000
```

## Endpoints

| Route | Purpose |
|-------|---------|
| `/` | HTML console with the four mandatory sections |
| `/api/summary` | JSON of all four sections |
| `/metrics` | Prometheus-compatible scrape output |

## Four mandatory sections

1. **System Health** — UP/DOWN status and exception count.
2. **Feature Quality Matrix** — quality scores per feature + routing/gate result.
3. **Drift Vector Status** — current month's drift summary (from `../drift/drift_trend.csv`).
4. **Budget Capital Utilisation** — spend vs daily/monthly caps with progress bars
   (from `../cost/cost_30day_projections.csv`).

Generate the backing data first with `python drift.py` and `python cost_analysis.py`.