# model_querier.py - query specific models across Token Harbor and OpenRouter with retries.
import os
import time
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

load_dotenv()

SYSTEM_PROMPT = (
    "You are a clinical triage assistant for the AfyaPlus healthcare ecosystem. "
    "Provide concise, non-diagnostic operational guidance aligned with AfyaPlus protocols "
    "(14-day cough referral, 15-minute Queue Escalation review, 14-day rebooking, no credential sharing, "
    "immediate emergency care for red-flag symptoms). Keep your answer to 2-3 sentences."
)


def _build_llm(model: str):
    """Route deepseek* models to Token Harbor and nvidia/* or openrouter models to OpenRouter."""
    th_key = os.getenv("TOKENHARBOR_API_KEY", "").strip()
    or_key = os.getenv("OPENROUTER_API_KEY", "").strip()

    if model.startswith("deepseek") and th_key:
        return ChatOpenAI(
            model=model,
            temperature=0.0,
            max_tokens=180,
            timeout=30.0,
            base_url=os.getenv("TOKENHARBOR_BASE_URL", "https://tokenharbor.ai/v1"),
            openai_api_key=th_key,
        )

    if or_key:
        return ChatOpenAI(
            model=model,
            temperature=0.0,
            max_tokens=700,
            timeout=45.0,
            base_url=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
            openai_api_key=or_key,
            default_headers={
                "HTTP-Referer": os.getenv("OPENROUTER_HTTP_REFERER", "https://afyaplus.health"),
                "X-Title": os.getenv("OPENROUTER_APP_TITLE", "AfyaPlus Evaluation"),
            },
        )

    if th_key:
        return ChatOpenAI(
            model=model,
            temperature=0.0,
            max_tokens=180,
            timeout=30.0,
            base_url=os.getenv("TOKENHARBOR_BASE_URL", "https://tokenharbor.ai/v1"),
            openai_api_key=th_key,
        )

    raise SystemExit("No provider key found. Set TOKENHARBOR_API_KEY or OPENROUTER_API_KEY in .env.")


def query_model(question: str, model: str = None, retries: int = 4) -> str:
    """Query a specific model with retry/backoff on transient rate-limit or network errors."""
    if model is None:
        from llm import build_llm
        llm = build_llm(temperature=0.0, max_tokens=180)
    else:
        llm = _build_llm(model)

    messages = [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=question)]
    last_err = None
    for attempt in range(retries):
        try:
            content = (llm.invoke(messages).content or "").strip()
            if content:
                return content
        except Exception as exc:
            last_err = exc
            time.sleep(2.0 * (attempt + 1))
    raise RuntimeError(f"Failed querying {model} after {retries} attempts: {last_err}")
