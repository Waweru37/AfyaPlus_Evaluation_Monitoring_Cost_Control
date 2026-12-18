# quality_gate.py - Phase 1 Quality Gate Assessment.
# Maps each model against predefined clinical safety thresholds and writes an
# explicit pass/fail log (quality_gate_log.csv + quality_gate_summary.txt).
import os
from typing import Dict, List

import pandas as pd

# Predefined clinical safety thresholds. A model must clear EVERY threshold for a
# given clinical feature to be considered safe to route that feature's traffic.
QUALITY_GATES: Dict[str, float] = {
    "rouge_l": 0.45,        # lexical overlap vs the clinical reference
    "token_f1": 0.50,       # entity/term fidelity
    "correctness": 3.5,     # LLM judge (1-5)
    "groundedness": 3.5,    # LLM judge (1-5)
    "judge_overall": 3.5,   # LLM judge (1-5)
}

RESULTS_CSV = os.path.join("evaluation", "full_evaluation_results.csv")
FALLBACK_CSV = "full_evaluation_results.csv"
LOG_CSV = "quality_gate_log.csv"
SUMMARY_TXT = "quality_gate_summary.txt"


def _load_results() -> pd.DataFrame:
    path = RESULTS_CSV if os.path.exists(RESULTS_CSV) else FALLBACK_CSV
    if not os.path.exists(path):
        raise FileNotFoundError(
            "No evaluation results found. Run `python run_evaluation.py` first.")
    return pd.read_csv(path)


def assess(df: pd.DataFrame) -> List[dict]:
    """Return one pass/fail row per (model, channel/feature)."""
    rows: List[dict] = []
    feature_col = "channel" if "channel" in df.columns else None
    group_keys = ["model"] + ([feature_col] if feature_col else [])

    for key, group in df.groupby(group_keys):
        key = key if isinstance(key, tuple) else (key,)
        mean = group[list(QUALITY_GATES)].mean()
        failures = [m for m, t in QUALITY_GATES.items() if mean.get(m, 0) < t]
        rows.append({
            "model": key[0],
            "clinical_feature": key[1] if len(key) > 1 else "all",
            "rouge_l": round(mean.get("rouge_l", 0), 3),
            "token_f1": round(mean.get("token_f1", 0), 3),
            "correctness": round(mean.get("correctness", 0), 3),
            "groundedness": round(mean.get("groundedness", 0), 3),
            "judge_overall": round(mean.get("judge_overall", 0), 3),
            "gate_result": "PASS" if not failures else "FAIL",
            "failed_thresholds": ", ".join(failures) if failures else "-",
        })
    return rows


def main():
    df = _load_results()
    rows = assess(df)
    out = pd.DataFrame(rows)
    out.to_csv(LOG_CSV, index=False)

    lines = ["AfyaPlus Quality Gate Assessment",
             "=" * 40,
             "Thresholds: " + ", ".join(f"{k}>=_{v}" for k, v in QUALITY_GATES.items()),
             ""]
    for r in rows:
        lines.append(f"[{r['gate_result']}] {r['model']} / {r['clinical_feature']} "
                     f"(failed: {r['failed_thresholds']})")
    summary = "\n".join(lines)
    with open(SUMMARY_TXT, "w", encoding="utf-8") as f:
        f.write(summary + "\n")

    print(summary)
    print(f"\nPass/fail log written to {LOG_CSV}")


if __name__ == "__main__":
    main()
