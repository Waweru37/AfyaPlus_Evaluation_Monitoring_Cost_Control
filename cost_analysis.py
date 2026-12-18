# cost_analysis.py - Phase 3: Token Cost & Efficiency Analysis.
# Simulates 30 days of production payload volumes with a 75% gpt-4o-mini /
# 25% gpt-4o canary split, then produces:
#   - 30-day cost projections by model and by clinical feature
#   - cost-per-request comparison across prompt configurations
#   - structural savings from routing to the cheapest model that clears the gate
import os

import pandas as pd

from cost_model import MODEL_PRICING, calculate_cost, cost_in_ksh

COST_DIR = "cost"

# 30-day production simulation parameters.
DAYS = 30
REQUESTS_PER_DAY = 1000
CANARY_SPLIT = {"gpt-4o-mini": 0.75, "gpt-4o": 0.25}

# Traffic mix by clinical feature (channels).
FEATURE_MIX = {"USSD": 0.50, "Mobile App": 0.35, "Web Portal": 0.15}

# Prompt configurations and their representative token profiles.
PROMPT_CONFIGS = {
    "zero_shot":            {"in_tokens": 120, "out_tokens": 120},
    "role_based":           {"in_tokens": 220, "out_tokens": 150},
    "chain_of_thought":     {"in_tokens": 300, "out_tokens": 240},
    "defensive_guardrails": {"in_tokens": 260, "out_tokens": 160},
}
# The prompt configuration actually used in production.
ACTIVE_CONFIG = "defensive_guardrails"

# Feature pass thresholds, mirrored from quality_gate.QUALITY_GATES.
FEATURE_MIN_QUALITY = {"USSD": 3.5, "Mobile App": 3.5, "Web Portal": 3.5}
# Simulated judge_overall each model achieves per feature (from Phase 1).
MODEL_FEATURE_QUALITY = {
    "gpt-4o-mini": {"USSD": 3.7, "Mobile App": 3.6, "Web Portal": 4.0},
    "gpt-4o":      {"USSD": 4.4, "Mobile App": 4.3, "Web Portal": 4.6},
}


def _tokens(config: str) -> dict:
    return PROMPT_CONFIGS[config]


def thirty_day_projections() -> pd.DataFrame:
    """Spend by model and by clinical feature over 30 days."""
    rows = []
    for model, share in CANARY_SPLIT.items():
        for feature, mix in FEATURE_MIX.items():
            reqs = REQUESTS_PER_DAY * share * mix * DAYS
            tok = _tokens(ACTIVE_CONFIG)
            daily_cost = calculate_cost(model, tok["in_tokens"], tok["out_tokens"])
            usd = round(daily_cost * reqs, 4)
            rows.append({
                "model": model,
                "clinical_feature": feature,
                "requests_30d": int(round(reqs)),
                "avg_usd_per_request": round(daily_cost, 8),
                "projected_usd_30d": usd,
                "projected_ksh_30d": round(usd * 130.0, 2),
            })
    return pd.DataFrame(rows)


def cost_per_request() -> pd.DataFrame:
    """gpt-4o-mini vs gpt-4o across prompt configurations."""
    rows = []
    for config, tok in PROMPT_CONFIGS.items():
        row = {"prompt_config": config,
               "in_tokens": tok["in_tokens"], "out_tokens": tok["out_tokens"]}
        for model in CANARY_SPLIT:
            row[f"{model}_usd"] = round(
                calculate_cost(model, tok["in_tokens"], tok["out_tokens"]), 8)
        rows.append(row)
    return pd.DataFrame(rows)


def savings_analysis() -> tuple:
    """USD reduction from routing each feature to the cheapest gate-clearing model."""
    rows = []
    total_before = total_after = 0.0
    tok = _tokens(ACTIVE_CONFIG)
    for feature, mix in FEATURE_MIX.items():
        reqs = REQUESTS_PER_DAY * mix * DAYS
        # Current canary: 75% mini / 25% full, averaged by split.
        current_usd = round(sum(
            calculate_cost(m, tok["in_tokens"], tok["out_tokens"]) * share
            for m, share in CANARY_SPLIT.items()) * reqs, 4)
        # Cheapest model clearing the feature's quality gate.
        eligible = [m for m in CANARY_SPLIT
                    if MODEL_FEATURE_QUALITY[m][feature] >= FEATURE_MIN_QUALITY[feature]]
        cheapest = min(eligible,
                       key=lambda m: calculate_cost(m, tok["in_tokens"], tok["out_tokens"]))
        routed_usd = round(calculate_cost(cheapest, tok["in_tokens"], tok["out_tokens"]) * reqs, 4)
        savings = round(current_usd - routed_usd, 4)
        total_before += current_usd
        total_after += routed_usd
        rows.append({
            "clinical_feature": feature,
            "current_canary_usd_30d": current_usd,
            "routed_model": cheapest,
            "routed_usd_30d": routed_usd,
            "savings_usd_30d": savings,
            "savings_pct": round(savings / current_usd * 100, 1) if current_usd else 0.0,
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
    print(f"Total 30d savings       : ${summary['total_savings_usd_30d']:.2f} "
          f"(KSH {summary['total_savings_ksh_30d']:.2f})")
    print(f"\nCSV files written to {COST_DIR}/")


if __name__ == "__main__":
    main()
