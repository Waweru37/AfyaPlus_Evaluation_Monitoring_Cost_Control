# model_querier.py - query a model for a hypothesis answer.
import os
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = (
    "You are a clinical triage assistant for the AfyaPlus healthcare ecosystem. "
    "Answer questions clearly and concisely. Be specific about clinical metrics, "
    "timelines, and triage protocols. Keep your answer to 2-4 sentences."
)


def _build_llm(model: str):
    """Build a ChatOpenAI for the given model id via the best configured provider."""
    th_key = os.getenv("TOKENHARBOR_API_KEY")
    or_key = os.getenv("OPENROUTER_API_KEY")
    if th_key:
        return ChatOpenAI(
            model=model,
            temperature=0.0,
            base_url=os.getenv("TOKENHARBOR_BASE_URL", "https://tokenharbor.ai/v1"),
            openai_api_key=th_key,
        )
    if or_key:
        return ChatOpenAI(
            model=model,
            temperature=0.0,
            base_url=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
            openai_api_key=or_key,
        )
    raise SystemExit("No provider key found. Set TOKENHARBOR_API_KEY or OPENROUTER_API_KEY in .env.")


def query_model(question: str, model: str = None) -> str:
    """Query a specific model. Defaults to the configured provider model."""
    if model is None:
        from llm import build_llm
        llm = build_llm(temperature=0.0, max_tokens=300)
    else:
        llm = _build_llm(model)
    messages = [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=question)]
    return llm.invoke(messages).content
