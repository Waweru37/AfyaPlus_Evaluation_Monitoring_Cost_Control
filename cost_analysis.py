# cost_analysis.py - Phase 3: Token Cost & Efficiency Analysis.
# Simulates 30 days of production payload volumes with a 75% / 25% canary split
# across the two evaluated models (deepseek-v4.1-flash:free and
# nvidia/nemotron-3-ultra-550b-a55b:free, priced at commercial reference rates in
# cost_model.py), reading REAL gate outcomes from quality_gate_log.csv.
import os
import pandas as pd
from cost_model import calculate_cost

COST_DIR = "cost"
GATE_CSV = "quality_gate_log.csv"

DAYS = 30
REQUESTS_PER_DAY = 1000

MODEL_A = "deepseek-v4.1-flash:free"
MODEL_B = "nvidia/nemotron-3-ultra-550b-a55b:free"
CANARY_SPLIT = {MODEL_A: 0.75, MODEL_B: 0.25}
FEATURE_MIX = {"USSD": 0.50, "Mobile App": 0.35, "Web Portal": 0.15}

PROMPT_CONFIGS = {
    "zero_shot":            {"in_tokens": 120, "out_tokens": 120},
    "role_based":           {"in_tokens": 220, "out_tokens": 150},
    "chain_of_thought":     {"in_tokens": 300, "out_tokens": 240},
    "defensive_guardrails": {"in_tokens": 260, "out_tokens": 160},
}
ACTIVE_CONFIG = "defensive_guardrails"


def _load_gate_table() -> pd.DataFrame:
    if not os.path.exists(GATE_CSV):
        raise FileNotFoundError(f"{GATE_CSV} not found. Run `python quality_gate.py` first.")
    return pd.read_csv(GATE_CSV)


def thirty_day_projections() -> pd.DataFrame:
    """Spend by model and clinical feature over 30 days under the 75/25 canary split."""
    rows = []
    tok = PROMPT_CONFIGS[ACTIVE_CONFIG]
    for model, share in CANARY_SPLIT.items():
        per_req = calculate_cost(model, tok["in_tokens"], tok["out_tokens"])
        for feature, mix in FEATURE_MIX.items():
            reqs = REQUESTS_PER_DAY * share * mix * DAYS
            usd = round(per_req * reqs, 4)
            rows.append({
                "model": model,
                "clinical_feature": feature,
                "requests_30d": int(round(reqs)),
                "avg_usd_per_request": round(per_req, 8),
                "projected_usd_30d": usd,
                "projected_ksh_30d": round(usd * 130.0, 2),
            })
    return pd.DataFrame(rows)


def cost_per_request() -> pd.DataFrame:
    """Compare both evaluated models across prompt configurations."""
    rows = []
    for config, tok in PROMPT_CONFIGS.items():
        row = {
            "prompt_config": config,
            "in_tokens": tok["in_tokens"],
            "out_tokens": tok["out_tokens"],
        }
        for model in CANARY_SPLIT:
            row[f"{model}_usd"] = round(
                calculate_cost(model, tok["in_tokens"], tok["out_tokens"]), 8
            )
        rows.append(row)
    return pd.DataFrame(rows)


def savings_analysis() -> tuple:
    """Route each feature using REAL quality_gate_log.csv PASS/FAIL outcomes."""
    gate_df = _load_gate_table()
    rows = []
    total_before = total_after = 0.0
    tok = PROMPT_CONFIGS[ACTIVE_CONFIG]

    for feature, mix in FEATURE_MIX.items():
        reqs = REQUESTS_PER_DAY * mix * DAYS
        current_usd = round(
            sum(
                calculate_cost(m, tok["in_tokens"], tok["out_tokens"]) * share
                for m, share in CANARY_SPLIT.items()
            ) * reqs,
            4,
        )

        f_rows = gate_df[gate_df["clinical_feature"] == feature]
        passing = f_rows[f_rows["gate_result"] == "PASS"]["model"].tolist()
        if passing:
            routed = min(
                passing,
                key=lambda m: calculate_cost(m, tok["in_tokens"], tok["out_tokens"]),
            )
            note = "Cleared all gates"
        else:
            # Neither model cleared every threshold; select highest judge_overall + flag RAG review
            best_row = f_rows.sort_values("judge_overall", ascending=False).iloc[0]
            routed = best_row["model"]
            note = f"Best judge_overall ({best_row['judge_overall']}); requires RAG grounding"

        routed_usd = round(calculate_cost(routed, tok["in_tokens"], tok["out_tokens"]) * reqs, 4)
        savings = round(current_usd - routed_usd, 4)
        total_before += current_usd
        total_after += routed_usd
        rows.append({
            "clinical_feature": feature,
            "current_canary_usd_30d": current_usd,
            "routed_model": routed,
            "routed_usd_30d": routed_usd,
            "savings_usd_30d": savings,
            "savings_pct": round(savings / current_usd * 100, 1) if current_usd else 0.0,
            "routing_note": note,
        })

    summary = {
        "total_current_usd_30d": round(total_before, 4),
        "total_routed_usd_30d": round(total_after, 4),
        "total_savings_usd_30d": round(total_before - total_after, 4),
        "total_savings_ksh_30d": round((total_before - total_after) * 130.0, 2),
    }
    return pd.DataFrame(rows), summary


def main():
    os.makedirs(COST_DIR, exist_ok=True)
    projections = thirty_day_projections()
    projections.to_csv(os.path.join(COST_DIR, "cost_30day_projections.csv"), index=False)

    per_req = cost_per_request()
    per_req.to_csv(os.path.join(COST_DIR, "cost_per_request.csv"), index=False)

    savings, summary = savings_analysis()
    savings.to_csv(os.path.join(COST_DIR, "savings_analysis.csv"), index=False)

    print("=== 30-day cost projections (75/25 canary split) ===")
    print(projections.to_string(index=False))
    print("\n=== Cost-per-request across prompt configurations (USD) ===")
    print(per_req.to_string(index=False))
    print("\n=== Structural savings from gate-aware routing ===")
    print(savings.to_string(index=False))
    print(f"\nTotal current 30d spend : ${summary['total_current_usd_30d']:.2f}")
    print(f"Total routed 30d spend  : ${summary['total_routed_usd_30d']:.2f}")
    print(
        f"Total 30d savings       : ${summary['total_savings_usd_30d']:.2f} "
        f"(KSH {summary['total_savings_ksh_30d']:.2f})"
    )


if __name__ == "__main__":
    main()
