# cost_model.py - per-model token pricing in USD and Kenyan Shillings.
# Representative per-1M-token list rates (USD). Verify against the provider's
# current pricing page before any financial decision.
MODEL_PRICING = {
    "deepseek-v4.1-flash":               {"input": 0.27 / 1_000_000, "output": 1.10 / 1_000_000},
    "nvidia/nemotron-3-ultra-550b-a55b": {"input": 0.20 / 1_000_000, "output": 0.60 / 1_000_000},
    "gpt-4o":                            {"input": 2.50 / 1_000_000, "output": 10.00 / 1_000_000},
    "gpt-4o-mini":                       {"input": 0.15 / 1_000_000, "output": 0.60 / 1_000_000},
}
USD_TO_KSH = 130.0


def _base_model(model: str) -> str:
    """Normalise a model id (e.g. 'deepseek-v4.1-flash' -> 'deepseek-v4.1-flash')."""
    return model.split(":")[0].strip()


def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    key = _base_model(model)
    if key not in MODEL_PRICING:
        raise ValueError(f"Model '{model}' untracked. Add it to MODEL_PRICING.")
    p = MODEL_PRICING[key]
    return round(prompt_tokens * p["input"] + completion_tokens * p["output"], 8)


def cost_in_ksh(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    return round(calculate_cost(model, prompt_tokens, completion_tokens) * USD_TO_KSH, 4)


if __name__ == "__main__":
    print(f"{'model':>34} | {'USD/req':>10} | {'KSH/req':>10}   (300 in / 180 out)")
    for model in MODEL_PRICING:
        usd = calculate_cost(model, 300, 180)
        print(f"{model:>34} | {usd:>10.6f} | {cost_in_ksh(model, 300, 180):>10.4f}")
