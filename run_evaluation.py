# run_evaluation.py - full evaluation loop over the held-out dataset.
# Evaluates BOTH gpt-4o-mini and gpt-4o per Week 3 capstone requirements.
import os
import pandas as pd
from tabulate import tabulate
from evaluation_data import EVAL_DATASET
from model_querier import query_model
from evaluator import evaluate_response
from llm_judge import llm_judge
from llm import has_provider

# Models under comparison per Week 3 notes (Phase 1).
MODELS = ["gpt-4o-mini", "gpt-4o"]


def evaluate_one_model(model: str) -> pd.DataFrame:
    """Run the full evaluation pipeline against a single model."""
    results = []
    for example in EVAL_DATASET:
        hypothesis = query_model(example["question"], model=model)
        auto = evaluate_response(example["reference"], hypothesis)
        judge = llm_judge(example["question"], example["reference"], hypothesis)
        results.append({
            "model": model,
            "id": example["id"],
            "channel": example.get("channel", ""),
            "question": example["question"],
            **auto,
            "correctness": judge.get("correctness", 0),
            "groundedness": judge.get("groundedness", 0),
            "relevance": judge.get("relevance", 0),
            "helpfulness": judge.get("helpfulness", 0),
            "judge_overall": judge.get("overall", 0),
        })
    return pd.DataFrame(results)


def run_full_evaluation() -> pd.DataFrame:
    """Evaluate both models and concatenate results."""
    frames = [evaluate_one_model(m) for m in MODELS]
    return pd.concat(frames, ignore_index=True)


if __name__ == "__main__":
    if not has_provider():
        print("[offline] No provider key configured. Set one in .env to run the full evaluation.")
        print("Offline metric demo instead:")
        from evaluator import evaluate_response as ev
        print(ev(EVAL_DATASET[0]["reference"], "Refer for respiratory testing after two weeks of cough."))
        raise SystemExit(0)

    df = run_full_evaluation()
    os.makedirs("evaluation", exist_ok=True)
    df.to_csv("full_evaluation_results.csv", index=False)
    df.to_csv(os.path.join("evaluation", "full_evaluation_results.csv"), index=False)

    # Per-model summary (Phase 1: Model Comparison Aggregation).
    print("\n=== Per-model mean scores (all 15 questions) ===")
    summary = df.groupby("model")[
        ["bleu_4", "rouge_l", "token_f1", "correctness",
         "groundedness", "relevance", "helpfulness", "judge_overall"]
    ].mean().round(3)
    print(tabulate(summary, headers='keys', tablefmt='grid', floatfmt=".3f"))

    # Per-channel breakdown (Phase 1: three clinical features / channels).
    print("\n=== Per-channel mean judge_overall ===")
    channel_summary = df.groupby(["model", "channel"])["judge_overall"].mean().round(3).unstack()
    print(tabulate(channel_summary, headers='keys', tablefmt='grid', floatfmt=".3f"))

    print("\nResults saved to full_evaluation_results.csv")
    print("Automated metrics scored 0-1. LLM Judge metrics scored 1-5.")
