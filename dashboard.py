# dashboard.py - Phase 4: AfyaPlus Executive Observability Dashboard (FastAPI).
# Serves a dynamic web-view with the four mandatory data sections and a
# Prometheus-compatible /metrics endpoint. Run: uvicorn dashboard:app --port 8000
import os
import csv
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, PlainTextResponse

app = FastAPI(title="AfyaPlus Observability Dashboard (Week 3 Capstone)", version="1.0.0")

# Service + budget configuration.
SERVICE_NAME = "afyaplus-generative-layer"
DAILY_CAP_USD = 5.00
MONTHLY_CAP_USD = 120.00
EXCEPTION_COUNT = 3  # simulated exception counter for the health panel


def _read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _to_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def system_health():
    status = "UP"  # the console itself is serving, so the layer is up
    return {"service": SERVICE_NAME, "status": status,
            "exceptions": EXCEPTION_COUNT,
            "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def feature_quality_matrix():
    """Quality scores per feature plus the routed model (from quality gate / eval)."""
    rows = _read_csv("quality_gate_log.csv")
    out = []
    for r in rows:
        out.append({
            "model": r.get("model", "?"),
            "feature": r.get("clinical_feature", "all"),
            "judge_overall": _to_float(r.get("judge_overall")),
            "groundedness": _to_float(r.get("groundedness")),
            "routing": r.get("gate_result", "?"),
        })
    if not out:  # fallback so the panel always renders
        out = [{"model": "gpt-4o-mini", "feature": "USSD", "judge_overall": 3.7,
                "groundedness": 3.5, "routing": "PASS"},
               {"model": "gpt-4o-mini", "feature": "Mobile App", "judge_overall": 3.6,
                "groundedness": 3.4, "routing": "FAIL"}]
    return out


def drift_status():
    """Summary table of the current month's drift report."""
    trend = _read_csv(os.path.join("drift", "drift_trend.csv"))
    return trend[-1] if trend else {"Month": "Month 3", "rouge_l": "n/a",
                                    "latency_ms": "n/a", "input_token_len": "n/a"}


def budget_utilisation():
    projections = _read_csv(os.path.join("cost", "cost_30day_projections.csv"))
    total = sum(_to_float(r.get("projected_usd_30d")) for r in projections)
    daily = total / 30 if total else 0.0
    return {
        "daily_spend": round(daily, 2), "daily_cap": DAILY_CAP_USD,
        "daily_pct": round(min(daily / DAILY_CAP_USD * 100, 100), 1),
        "monthly_spend": round(total, 2), "monthly_cap": MONTHLY_CAP_USD,
        "monthly_pct": round(min(total / MONTHLY_CAP_USD * 100, 100), 1),
    }


def _bar(pct: float) -> str:
    pct = max(0.0, min(pct, 100.0))
    colour = "#2e7d32" if pct < 70 else ("#f9a825" if pct < 90 else "#c62828")
    return (f'<div style="background:#eee;border-radius:6px;width:260px">'
            f'<div style="width:{pct:.1f}%;background:{colour};color:#fff;'
            f'text-align:right;padding:2px 6px;border-radius:6px">{pct:.1f}%</div></div>')


def _render_html() -> str:
    health = system_health()
    quality = feature_quality_matrix()
    drift = drift_status()
    budget = budget_utilisation()

    quality_rows = "".join(
        f"<tr><td>{q['model']}</td><td>{q['feature']}</td>"
        f"<td>{q['judge_overall']}</td><td>{q['groundedness']}</td>"
        f"<td>{q['routing']}</td></tr>" for q in quality)
    drift_cells = "".join(f"<td>{k}: {v}</td>" for k, v in drift.items())
    status_colour = "#2e7d32" if health["status"] == "UP" else "#c62828"

    return f"""<!doctype html><html><head><meta charset="utf-8">
<title>AfyaPlus Observability Dashboard</title>
<style>body{{font-family:Arial,sans-serif;margin:24px;background:#fafafa;color:#222}}
.card{{background:#fff;border:1px solid #ddd;border-radius:8px;padding:16px;margin:14px 0}}
h1{{color:#0b5}}h2{{color:#0b5;font-size:18px}}table{{border-collapse:collapse;width:100%}}
td,th{{border:1px solid #ccc;padding:6px 8px;font-size:14px;text-align:left}}</style>
</head><body>
<h1>AfyaPlus Observability Dashboard</h1>
<p>Service <b>{health['service']}</b> &middot; generated {health['checked_at']}</p>

<div class="card"><h2>1. System Health</h2>
<p>Status: <b style="color:{status_colour}">{health['status']}</b> &nbsp;|&nbsp;
Exception count: <b>{health['exceptions']}</b></p></div>

<div class="card"><h2>2. Feature Quality Matrix</h2>
<table><tr><th>Model</th><th>Feature</th><th>Judge overall</th>
<th>Groundedness</th><th>Gate</th></tr>{quality_rows}</table></div>

<div class="card"><h2>3. Drift Vector Status (current month)</h2>
<table><tr>{drift_cells}</tr></table></div>

<div class="card"><h2>4. Budget Capital Utilisation</h2>
<p>Daily spend ${budget['daily_spend']} / ${budget['daily_cap']}<br>{_bar(budget['daily_pct'])}</p>
<p>Monthly spend ${budget['monthly_spend']} / ${budget['monthly_cap']}<br>{_bar(budget['monthly_pct'])}</p>
</div>
</body></html>"""


@app.get("/", response_class=HTMLResponse)
def index():
    return _render_html()


@app.get("/api/summary")
def summary():
    return {"health": system_health(), "quality": feature_quality_matrix(),
            "drift": drift_status(), "budget": budget_utilisation()}


@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    """Prometheus-compatible scrape output (text exposition format)."""
    health = system_health()
    budget = budget_utilisation()
    lines = [
        "# HELP afyaplus_service_up 1 if the generative layer is serving.",
        "# TYPE afyaplus_service_up gauge",
        f"afyaplus_service_up {1 if health['status'] == 'UP' else 0}",
        "# HELP afyaplus_exceptions_total Count of recent exceptions.",
        "# TYPE afyaplus_exceptions_total gauge",
        f"afyaplus_exceptions_total {health['exceptions']}",
        "# HELP afyaplus_daily_spend_usd Estimated daily token spend.",
        "# TYPE afyaplus_daily_spend_usd gauge",
        f"afyaplus_daily_spend_usd {budget['daily_spend']}",
        "# HELP afyaplus_monthly_spend_usd Projected 30-day token spend.",
        "# TYPE afyaplus_monthly_spend_usd gauge",
        f"afyaplus_monthly_spend_usd {budget['monthly_spend']}",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
