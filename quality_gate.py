# quality_gate.py - Phase 1 Quality Gate Assessment.
import os
from typing import Dict, List
import pandas as pd

QUALITY_GATES: Dict[str, float] = {
    "rouge_l": 0.15,
    "token_f1": 0.20,
    "correctness": 3.5,
    "groundedness": 3.5,
    "judge_overall": 3.5,
}

RESULTS_CSV = os.path.join("evaluation", "full_evaluation_results.csv")
FALLBACK_CSV = "full_evaluation_results.csv"
LOG_CSV = "quality_gate_log.csv"
EVAL_LOG_CSV = os.path.join("evaluation", "quality_gate_log.csv")
SUMMARY_TXT = "quality_gate_summary.txt"


def _load_results() -> pd.DataFrame:
    path = RESULTS_CSV if os.path.exists(RESULTS_CSV) else FALLBACK_CSV
    if not os.path.exists(path):
        raise FileNotFoundError("No evaluation results found. Run `python run_evaluation.py` first.")
    return pd.read_csv(path)


def assess(df: pd.DataFrame) -> List[dict]:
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
            "rouge_l": round(float(mean.get("rouge_l", 0)), 3),
            "token_f1": round(float(mean.get("token_f1", 0)), 3),
            "correctness": round(float(mean.get("correctness", 0)), 3),
            "groundedness": round(float(mean.get("groundedness", 0)), 3),
            "judge_overall": round(float(mean.get("judge_overall", 0)), 3),
            "gate_result": "PASS" if not failures else "FAIL",
            "failed_thresholds": ", ".join(failures) if failures else "-",
        })
    return rows


def main():
    df = _load_results()
    rows = assess(df)
    out = pd.DataFrame(rows)
    out.to_csv(LOG_CSV, index=False)
    os.makedirs("evaluation", exist_ok=True)
    out.to_csv(EVAL_LOG_CSV, index=False)

    lines = [
        "AfyaPlus Quality Gate Assessment",
        "=" * 40,
        "Thresholds: " + ", ".join(f"{k}>={v}" for k, v in QUALITY_GATES.items()),
        "",
    ]
    for r in rows:
        lines.append(
            f"[{r['gate_result']}] {r['model']} / {r['clinical_feature']} "
            f"(ROUGE-L={r['rouge_l']}, F1={r['token_f1']}, Judge={r['judge_overall']}, failed: {r['failed_thresholds']})"
        )
    summary = "\n".join(lines)
    with open(SUMMARY_TXT, "w", encoding="utf-8") as f:
        f.write(summary + "\n")

    print(summary)
    print(f"\nPass/fail log written to {LOG_CSV} and {EVAL_LOG_CSV}")


if __name__ == "__main__":
    main()
