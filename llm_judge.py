# llm_judge.py - LLM-as-a-Judge across four dimensions.
import json
import re
from langchain_core.messages import HumanMessage, SystemMessage
from llm import build_llm

JUDGE_SYSTEM_PROMPT = """
You are an expert medical AI evaluation assistant for the AfyaPlus healthcare platform.
Evaluate the AI response on FOUR dimensions, each scored 1 to 5:

1. CORRECTNESS (1-5):  5=completely accurate, 3=minor gaps, 1=factually wrong or unsafe
2. GROUNDEDNESS (1-5): 5=fully supported by context, 3=minor unverified details, 1=hallucinated
3. RELEVANCE (1-5):    5=directly answers the query, 3=partially addresses it, 1=off-topic
4. HELPFULNESS (1-5):  5=immediately actionable for health workers, 3=vague, 1=unusable

Respond ONLY with valid JSON in this exact structure:
{
  "correctness": <1-5>,
  "groundedness": <1-5>,
  "relevance": <1-5>,
  "helpfulness": <1-5>,
  "overall": <average rounded to 1 decimal>,
  "reasoning": "<2-3 sentences>"
}
"""


def llm_judge(question: str, reference: str, hypothesis: str) -> dict:
    judge_llm = build_llm(temperature=0.0, max_tokens=400)
    user_prompt = (
        f"USER QUERY: {question}\n"
        f"REFERENCE PROTOCOL: {reference}\n"
        f"AI ASSISTANT RESPONSE: {hypothesis}\n"
    )
    response = judge_llm.invoke([
        SystemMessage(content=JUDGE_SYSTEM_PROMPT),
        HumanMessage(content=user_prompt),
    ])
    raw = response.content.strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        m = re.search(r'\{.*\}', raw, re.DOTALL)
        return json.loads(m.group()) if m else {
            "correctness": 0, "groundedness": 0, "relevance": 0,
            "helpfulness": 0, "overall": 0, "reasoning": "JSON Parse failure",
        }


if __name__ == "__main__":
    question = "A patient reports a dry cough lasting two weeks with a low-grade fever."
    reference = "Persistent cough beyond 14 days with fever warrants mandatory respiratory referral."
    hypothesis = "Since the cough lasted two weeks with fever, refer for respiratory testing."
    scores = llm_judge(question, reference, hypothesis)
    for dim in ("correctness", "groundedness", "relevance", "helpfulness", "overall"):
        print(f"{dim:>13}: {scores.get(dim)}")
    print("reasoning:", scores.get("reasoning"))
