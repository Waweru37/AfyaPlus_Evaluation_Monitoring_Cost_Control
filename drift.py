# drift.py - Phase 2: Statistical Drift Detection over three simulated months.
# Simulates three months of AfyaPlus production traffic, builds monthly drift
# reports (Evidently AI if installed, otherwise a self-contained HTML fallback
# containing the same statistics), writes the monthly drift-trend table, and an
# automated alert log that flags the exact month and column that first drifted.
import os
import random
from typing import List, Tuple

import numpy as np
import pandas as pd

from evaluation_data import EVAL_DATASET

DRIFT_DIR = "drift"
MONTHS = ("Month 1", "Month 2", "Month 3")
# Reference baselines (Month 1) and small perturbations injected into later months.
DRIFT_FEATURES = ["rouge_l", "latency_ms", "input_token_len"]
# A column is flagged as drifted when its monthly mean moves more than this
# fraction from the Month-1 baseline.
DRIFT_THRESHOLD = 0.15


def simulate_monthly_traffic(rows_per_month: int = 60, seed: int = 7) -> dict:
    """Return {month: DataFrame} of simulated production traffic metrics.

    Month 1 is the stable baseline; Months 2 and 3 progressively degrade
    ROUGE-L (quality drift), latency (infrastructure drift) and input token
    length (input-distribution drift) to exercise the detector.
    """
    rng = random.Random(seed)
    np_rng = np.random.default_rng(seed)

    baselines = {
        "rouge_l": 0.62,
        "latency_ms": 900.0,
        "input_token_len": 42.0,
    }
    # Per-month multiplicative and additive drift factors.
    month_factors = {
        "Month 1": {"rouge_l": 1.00, "latency_ms": 1.00, "input_token_len": 1.00},
        "Month 2": {"rouge_l": 0.97, "latency_ms": 1.08, "input_token_len": 1.04},
        "Month 3": {"rouge_l": 0.80, "latency_ms": 1.35, "input_token_len": 1.25},
    }

    frames = {}
    for month in MONTHS:
        factor = month_factors[month]
        records = []
        for i in range(rows_per_month):
            ex = EVAL_DATASET[i % len(EVAL_DATASET)]
            rouge = baselines["rouge_l"] * factor["rouge_l"] + np_rng.normal(0, 0.05)
            latency = baselines["latency_ms"] * factor["latency_ms"] + np_rng.normal(0, 90)
            tokens = baselines["input_token_len"] * factor["input_token_len"] + np_rng.normal(0, 6)
            records.append({
                "id": f"{month.replace(' ', '_')}_{i:03d}",
                "channel": ex.get("channel", "Web Portal"),
                "question": ex["question"],
                "rouge_l": round(max(0.0, min(1.0, rouge)), 4),
                "latency_ms": round(max(50.0, latency), 1),
                "input_token_len": round(max(5.0, tokens), 1),
            })
        frames[month] = pd.DataFrame(records)
    return frames


def drift_trend_table(frames: dict) -> pd.DataFrame:
    """Monthly means of ROUGE-L, latency_ms and input token length."""
    return pd.DataFrame({month: frames[month][DRIFT_FEATURES].mean()
                         for month in MONTHS}).T.round(3)


def detect_drift(trend: pd.DataFrame) -> List[dict]:
    """Flag the exact month and column that first drifted beyond the threshold."""
    alerts = []
    baseline = trend.loc["Month 1"]
    for month in MONTHS[1:]:
        for col in DRIFT_FEATURES:
            base_val = baseline[col]
            cur_val = trend.loc[month, col]
            change = (cur_val - base_val) / base_val if base_val else 0.0
            if abs(change) > DRIFT_THRESHOLD:
                alerts.append({
                    "month": month, "column": col,
                    "baseline": round(base_val, 3), "observed": round(cur_val, 3),
                    "pct_change": round(change * 100, 1),
                })
    # Keep only the FIRST drifting month per column.
    first_seen = {}
    for a in alerts:
        first_seen.setdefault(a["column"], a)
    return list(first_seen.values())


def _fallback_html(month: str, frame: pd.DataFrame, trend: pd.DataFrame,
                   alerts: List[dict]) -> str:
    """Self-contained HTML drift snapshot used when Evidently AI is unavailable."""
    rows = "".join(
        f"<tr><td>{r['id']}</td><td>{r['channel']}</td>"
        f"<td>{r['rouge_l']}</td><td>{r['latency_ms']}</td>"
        f"<td>{r['input_token_len']}</td></tr>"
        for _, r in frame.head(25).iterrows())
    trend_rows = "".join(
        f"<tr><td>{m}</td><td>{trend.loc[m, 'rouge_l']}</td>"
        f"<td>{trend.loc[m, 'latency_ms']}</td>"
        f"<td>{trend.loc[m, 'input_token_len']}</td></tr>" for m in MONTHS)
    alert_rows = "".join(
        f"<li>{a['month']} :: <b>{a['column']}</b> moved "
        f"{a['pct_change']}% (baseline {a['baseline']} -> {a['observed']})</li>"
        for a in alerts) or "<li>No column exceeded the drift threshold.</li>"
    return f"""<!doctype html><html><head><meta charset="utf-8">
<title>AfyaPlus Drift Report - {month}</title>
<style>body{{font-family:Arial,sans-serif;margin:24px}}table{{border-collapse:collapse}}
td,th{{border:1px solid #ccc;padding:4px 8px;font-size:13px}}h2{{color:#0b5}}</style></head>
<body><h1>AfyaPlus Evidently-style Drift Report &mdash; {month}</h1>
<p>Rows sampled: {len(frame)}. Features monitored: {', '.join(DRIFT_FEATURES)}.</p>
<h2>Monthly drift trend</h2><table><tr><th>Month</th><th>ROUGE-L</th>
<th>latency_ms</th><th>input_token_len</th></tr>{trend_rows}</table>
<h2>First-drift alerts</h2><ul>{alert_rows}</ul>
<h2>Sample predictions (first 25 rows)</h2>
<table><tr><th>id</th><th>channel</th><th>rouge_l</th><th>latency_ms</th>
<th>input_token_len</th></tr>{rows}</table>
<p><em>Fallback report generated by drift.py (Evidently AI not installed).</em></p>
</body></html>"""


def _try_evidently_report(month: str, reference: pd.DataFrame, current: pd.DataFrame,
                          out_path: str) -> bool:
    """Attempt an Evidently AI HTML report; return True on success."""
    try:
        from evidently.report import Report
        from evidently.metric_preset import DataDriftPreset
    except Exception:
        return False
    try:
        report = Report(metrics=[DataDriftPreset()])
        report.run(reference_data=reference[DRIFT_FEATURES],
                   current_data=current[DRIFT_FEATURES])
        report.save_html(out_path)
        return True
    except Exception:
        return False


def main():
    os.makedirs(DRIFT_DIR, exist_ok=True)
    frames = simulate_monthly_traffic()
    trend = drift_trend_table(frames)
    alerts = detect_drift(trend)

    # Three monthly HTML reports (Evidently if available, else fallback).
    for i, month in enumerate(MONTHS):
        out_path = os.path.join(DRIFT_DIR, f"drift_report_month{i + 1}.html")
        reference = frames["Month 1"]
        if not _try_evidently_report(month, reference, frames[month], out_path):
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(_fallback_html(month, frames[month], trend, alerts))
        print(f"  wrote {out_path}")

    trend.rename_axis("month").to_csv(os.path.join(DRIFT_DIR, "drift_trend.csv"))
    print("\n=== Drift trend table (monthly means) ===")
    print(trend.to_string())

    alert_lines = ["AfyaPlus Drift Alert Log", "=" * 30]
    for a in alerts:
        alert_lines.append(
            f"ALERT {a['month']}: column '{a['column']}' drifted "
            f"{a['pct_change']}% (baseline {a['baseline']} -> {a['observed']}).")
    if not alerts:
        alert_lines.append("No drift detected above threshold.")
    alert_text = "\n".join(alert_lines)
    with open(os.path.join(DRIFT_DIR, "drift_alerts.log"), "w", encoding="utf-8") as f:
        f.write(alert_text + "\n")
    print("\n" + alert_text)
    print(f"\nReports + trend + alerts written to {DRIFT_DIR}/")


if __name__ == "__main__":
    main()
