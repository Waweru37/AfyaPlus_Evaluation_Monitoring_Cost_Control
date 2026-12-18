# run_evaluation.py - Phase 1 evaluation loop over two models across all 15 questions.
# Evaluates deepseek-v4.1-flash:free (Token Harbor) and nvidia/nemotron-3-ultra-550b-a55b:free (OpenRouter)
# with incremental CSV checkpointing so zero completed rows are wasted.
import os
import pandas as pd
from tabulate import tabulate
from evaluation_data import EVAL_DATASET
from model_querier import query_model
from evaluator import evaluate_response
from llm_judge import llm_judge
from llm import has_provider

MODELS = [
    os.getenv("EVAL_MODEL_A", "deepseek-v4.1-flash:free"),
    os.getenv("EVAL_MODEL_B", "nvidia/nemotron-3-ultra-550b-a55b:free"),
]

OUT_ROOT = "full_evaluation_results.csv"
OUT_DIR_CSV = os.path.join("evaluation", "full_evaluation_results.csv")


def run_full_evaluation() -> pd.DataFrame:
    os.makedirs("evaluation", exist_ok=True)
    existing = {}
    if os.path.exists(OUT_ROOT):
        prev_df = pd.read_csv(OUT_ROOT)
        for _, r in prev_df.iterrows():
            existing[(r["model"], r["id"])] = r.to_dict()

    rows = []
    for model in MODELS:
        for example in EVAL_DATASET:
            key = (model, example["id"])
            if key in existing and existing[key].get("judge_overall", 0) > 0:
                rows.append(existing[key])
                print(f"[cached] {model} | {example['id']}")
                continue

            print(f"[eval] {model} | {example['id']} ({example['channel']})...")
            hypothesis = query_model(example["question"], model=model)
            auto = evaluate_response(example["reference"], hypothesis)
            judge = llm_judge(example["question"], example["reference"], hypothesis)
            row = {
                "model": model,
                "id": example["id"],
                "channel": example["channel"],
                "question": example["question"],
                "hypothesis": hypothesis,
                **auto,
                "correctness": judge.get("correctness", 0),
                "groundedness": judge.get("groundedness", 0),
                "relevance": judge.get("relevance", 0),
                "helpfulness": judge.get("helpfulness", 0),
                "judge_overall": judge.get("overall", 0),
            }
            rows.append(row)
            df_partial = pd.DataFrame(rows)
            df_partial.to_csv(OUT_ROOT, index=False)
            df_partial.to_csv(OUT_DIR_CSV, index=False)

    df = pd.DataFrame(rows)
    df.to_csv(OUT_ROOT, index=False)
    df.to_csv(OUT_DIR_CSV, index=False)
    return df


if __name__ == "__main__":
    if not has_provider():
        raise SystemExit("No provider key configured in .env.")

    df = run_full_evaluation()

    print("\n=== Per-model mean scores (all 15 questions) ===")
    summary = df.groupby("model")[
        ["bleu_4", "rouge_l", "token_f1", "correctness",
         "groundedness", "relevance", "helpfulness", "judge_overall"]
    ].mean().round(3)
    print(tabulate(summary, headers="keys", tablefmt="grid", floatfmt=".3f"))

    print("\n=== Per-channel mean judge_overall ===")
    channel_summary = df.groupby(["model", "channel"])["judge_overall"].mean().round(3).unstack()
    print(tabulate(channel_summary, headers="keys", tablefmt="grid", floatfmt=".3f"))
    print(f"\nSaved {len(df)} rows to {OUT_ROOT} and {OUT_DIR_CSV}")
