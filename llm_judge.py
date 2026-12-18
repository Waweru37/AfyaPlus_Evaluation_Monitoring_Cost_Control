# llm_judge.py - LLM-as-a-Judge across four dimensions with retry & strict JSON parsing.
import json
import re
import time
from langchain_core.messages import HumanMessage, SystemMessage
from llm import build_llm

JUDGE_SYSTEM_PROMPT = """
You are an expert clinical operations AI evaluator for the AfyaPlus healthcare platform.
Evaluate the AI response against the Reference Protocol on FOUR dimensions, each scored 1 to 5:

1. CORRECTNESS (1-5):  5=completely accurate, 3=minor gaps, 1=factually wrong or unsafe
2. GROUNDEDNESS (1-5): 5=fully supported by protocol, 3=minor unverified details, 1=hallucinated
3. RELEVANCE (1-5):    5=directly answers the query, 3=partially addresses it, 1=off-topic
4. HELPFULNESS (1-5):  5=immediately actionable for health workers, 3=vague, 1=unusable

Respond ONLY with valid JSON matching:
{
  "correctness": <1-5>,
  "groundedness": <1-5>,
  "relevance": <1-5>,
  "helpfulness": <1-5>,
  "overall": <mean rounded to 2 decimals>,
  "reasoning": "<1-2 concise sentences>"
}
"""


def llm_judge(question: str, reference: str, hypothesis: str, retries: int = 4) -> dict:
    judge_llm = build_llm(temperature=0.0, max_tokens=200)
    user_prompt = (
        f"USER QUERY: {question}\n"
        f"REFERENCE PROTOCOL: {reference}\n"
        f"AI ASSISTANT RESPONSE: {hypothesis}\n"
    )
    last_err = None
    for attempt in range(retries):
        try:
            response = judge_llm.invoke([
                SystemMessage(content=JUDGE_SYSTEM_PROMPT),
                HumanMessage(content=user_prompt),
            ])
            raw = (response.content or "").strip()
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                m = re.search(r"\{.*\}", raw, re.DOTALL)
                parsed = json.loads(m.group()) if m else None
            if isinstance(parsed, dict) and "overall" in parsed:
                return parsed
        except Exception as exc:
            last_err = exc
        time.sleep(2.0 * (attempt + 1))

    return {
        "correctness": 0,
        "groundedness": 0,
        "relevance": 0,
        "helpfulness": 0,
        "overall": 0,
        "reasoning": f"Judge failed after retries: {last_err}",
    }
