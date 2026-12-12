# baseline.py: the naive version. Sends the WHOLE knowledge base every time.
import glob
import json
import os
import time

from google import genai
from google.genai import errors, types

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


def load_kb():
    text = ""
    for path in sorted(glob.glob("kb/*")):
        with open(path, encoding="utf-8") as f:
            text += f.read() + "\n"
    return text


SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you
are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE:
{kb}
"""


def call_llm(system, user):
    """Call Gemini Flash via google-genai with backoff retries and fallback."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set in environment or .env")
    client = genai.Client(api_key=api_key)
    config = types.GenerateContentConfig(
        system_instruction=system,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )
    delays = (2, 4, 8, 16)
    response = None
    for attempt in range(len(delays) + 1):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=user,
                config=config,
            )
            break
        except (errors.ServerError, errors.APIError) as exc:
            if getattr(exc, "code", None) not in (429, 503):
                raise
            if attempt < len(delays):
                time.sleep(delays[attempt])
            else:
                response = client.models.generate_content(
                    model="gemini-2.5-flash-lite",
                    contents=user,
                    config=config,
                )
    usage = response.usage_metadata
    tok_in = (usage.prompt_token_count or 0) if usage else 0
    tok_out = (usage.candidates_token_count or 0) if usage else 0
    return (response.text or "").strip(), tok_in, tok_out


def answer(question):
    kb = load_kb()
    start = time.time()
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question)
    return {
        "question": question,
        "answer": text,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "latency_s": round(time.time() - start, 2),
    }


if __name__ == "__main__":
    with open("eval/questions.txt", encoding="utf-8") as f:
        questions = [q.strip() for q in f if q.strip()]
    results = [answer(q) for q in questions]
    with open("results_baseline.json", "w", encoding="utf-8") as out:
        json.dump(results, out, indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")