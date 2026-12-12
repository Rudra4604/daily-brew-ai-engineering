# optimized.py: token-efficient Brew Buddy with zero-token pre-checks and top-2 KB retrieval.
import glob
import json
import math
import os
import re
import time

from google import genai
from google.genai import errors, types

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_PATH = os.path.join(BASE_DIR, "response_cache.json")
MODEL_NAME = "gemini-3.5-flash-lite"
FALLBACK_MODEL_NAME = "gemini-2.5-flash-lite"

SYSTEM_PROMPT = (
    "You are Brew Buddy for Daily Brew. Answer concisely using ONLY the KB below. "
    "If the answer is not in the KB, say you're unsure and offer support. Never give medical advice.\n\n"
    "KB:\n{kb}"
)

MEDICAL_PATTERNS = re.compile(
    r"\b(pregnan\w*|heart\s*condition\w*|heart\s*disease|blood\s*pressure|bp|medication\w*|"
    r"medicine\w*|doctor|breastfeed\w*|nursing|diabet\w*|medical)\b",
    re.IGNORECASE,
)

OFFTOPIC_PATTERNS = re.compile(
    r"\b(ipl|cricket|match|score|football|soccer|movie\w*|film\w*|bollywood|"
    r"weather|politic\w*|election\w*|stock\w*|bitcoin|crypto)\b",
    re.IGNORECASE,
)

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "do", "does",
    "for", "from", "how", "i", "if", "in", "is", "it", "me", "my", "of", "on",
    "or", "our", "should", "so", "that", "the", "their", "them", "there", "this",
    "to", "we", "what", "when", "where", "which", "who", "will", "with", "you", "your",
}

# Maps English and basic Hinglish query terms to KB vocabulary.
SYNONYMS = {
    "ghar": {"home", "coarse", "water", "steep", "fridge", "strain"},
    "kaise": {"mix", "steep", "make", "how"},
    "banate": {"mix", "steep", "make", "brewing"},
    "banaye": {"mix", "steep", "make", "brewing"},
    "paani": {"water", "cold"},
    "daalna": {"mix", "part", "parts"},
    "kitna": {"part", "parts", "price", "priced", "cost"},
    "kitne": {"priced", "price", "600", "540", "450", "850", "350"},
    "price": {"priced", "540", "600", "450", "850", "350", "60", "40"},
    "chahiye": {"available", "pack", "6-pack", "buy"},
    "milegi": {"available", "free", "shipping", "799"},
    "milega": {"available", "free", "shipping", "799"},
    "kya": {"free", "shipping"},
    "order": {"orders", "ship", "delivery", "number", "support", "cancelled"},
    "package": {"orders", "ship", "delivery", "support"},
    "arrived": {"delivery", "damaged", "48", "replacement"},
    "delivery": {"orders", "ship", "delivery", "business", "days", "shipping"},
    "shipping": {"shipping", "ship", "799", "free", "60", "delivery"},
    "fridge": {"refrigerated", "2-6", "steep", "cold"},
    "store": {"refrigerated", "airtight", "sunlight", "opened"},
    "last": {"days", "weeks", "shelf", "life", "months"},
    "shelf": {"shelf", "life", "months", "unopened"},
    "caffeine": {"caffeine", "mg", "150", "60"},
    "grind": {"grind", "grinds", "fine", "medium", "coarse", "pre-ground"},
    "french": {"coarse", "french", "press"},
    "discount": {"code", "firstbrew10", "10%", "save", "15%"},
    "first-time": {"first", "firstbrew10", "10%"},
    "broken": {"damaged", "photo", "48", "replacement", "refund"},
    "return": {"returns", "opened", "damaged", "replacement", "refund"},
    "replacement": {"replacement", "refund", "damaged", "48", "photo"},
    "cancel": {"cancelled", "dispatched", "shipped"},
    "support": {"support", "monday", "saturday", "email", "whatsapp", "ist"},
    "reach": {"email", "whatsapp", "support", "monday", "saturday"},
    "available": {"available", "monday", "saturday", "9:00", "6:00", "ist"},
}

PHRASE_BOOSTS = [
    ("cold brew", {"cold", "brew"}),
    ("hazelnut", {"hazelnut"}),
    ("instant coffee", {"instant", "coffee"}),
    ("french press", {"french", "press", "coarse"}),
    ("free shipping", {"free", "shipping", "799"}),
    ("shelf life", {"shelf", "life", "months"}),
    ("discount code", {"firstbrew10", "10%"}),
    ("support team", {"support", "monday", "whatsapp"}),
]

_KB_ENTRIES = None
_DOC_FREQ = None
_CLIENT = None
_CACHE = None
_STATS = {
    "hits": 0,
    "misses": 0,
    "saved_input_tokens": 0,
    "saved_output_tokens": 0,
    "saved_latency_s": 0.0,
}


def normalize_question(question):
    return " ".join(question.lower().split())


def _load_cache():
    global _CACHE
    if _CACHE is None:
        if os.path.exists(CACHE_PATH):
            with open(CACHE_PATH, encoding="utf-8") as f:
                _CACHE = json.load(f)
        else:
            _CACHE = {}
    return _CACHE


def _save_cache():
    if _CACHE is not None:
        with open(CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(_CACHE, f, indent=2, ensure_ascii=False)


def _load_kb_entries():
    global _KB_ENTRIES, _DOC_FREQ
    if _KB_ENTRIES is None:
        entries = []
        df = {}
        for path in sorted(glob.glob(os.path.join(BASE_DIR, "kb", "*.txt"))):
            with open(path, encoding="utf-8") as f:
                text = f.read().strip()
            tokens = set(re.findall(r"[a-z0-9%-]+", text.lower())) - STOPWORDS
            for tok in tokens:
                df[tok] = df.get(tok, 0) + 1
            entries.append((os.path.basename(path), text, tokens))
        _KB_ENTRIES = entries
        _DOC_FREQ = df
    return _KB_ENTRIES


def precheck(question):
    """Return a zero-token answer for medical or clearly off-topic queries, else None."""
    if MEDICAL_PATTERNS.search(question):
        return (
            "Daily Brew products are food, not medicine. For pregnancy, heart conditions, "
            "or medication questions, please consult your doctor."
        )
    if OFFTOPIC_PATTERNS.search(question):
        return (
            "I can only help with Daily Brew coffee products, orders, and brewing. "
            "Let me know if you have a question about Daily Brew!"
        )
    return None


def retrieve_kb(question, k=2):
    """Return the top k most relevant KB entries using IDF-weighted keyword/synonym matching."""
    q_lower = question.lower()
    raw_tokens = set(re.findall(r"[a-z0-9%-]+", q_lower)) - STOPWORDS
    expanded = set(raw_tokens)
    for tok in raw_tokens:
        expanded.update(SYNONYMS.get(tok, ()))

    entries = _load_kb_entries()
    n_docs = len(entries)

    def idf(tok):
        return math.log((n_docs + 1) / (_DOC_FREQ.get(tok, 0) + 1)) + 1.0

    scored = []
    for name, text, doc_tokens in entries:
        score = sum(idf(t) * 2.0 for t in (raw_tokens & doc_tokens))
        score += sum(idf(t) for t in ((expanded - raw_tokens) & doc_tokens))
        for phrase, boost_words in PHRASE_BOOSTS:
            if phrase in q_lower and boost_words <= doc_tokens:
                score += 3.0
        scored.append((score, name, text))

    scored.sort(key=lambda item: (-item[0], item[1]))
    return "\n".join(text for _, _, text in scored[:k])


def call_llm(system, user):
    """Call Gemini Flash Lite via google-genai with backoff retries and fallback."""
    global _CLIENT
    if _CLIENT is None:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is not set in environment or .env")
        _CLIENT = genai.Client(api_key=api_key)

    config = types.GenerateContentConfig(
        system_instruction=system,
        max_output_tokens=120,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )
    delays = (2, 4, 8, 16)
    response = None
    for attempt in range(len(delays) + 1):
        try:
            response = _CLIENT.models.generate_content(
                model=MODEL_NAME,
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
                response = _CLIENT.models.generate_content(
                    model=FALLBACK_MODEL_NAME,
                    contents=user,
                    config=config,
                )
    usage = response.usage_metadata
    tok_in = (usage.prompt_token_count or 0) if usage else 0
    tok_out = (usage.candidates_token_count or 0) if usage else 0
    return (response.text or "").strip(), tok_in, tok_out


def answer(question):
    start = time.time()
    pre = precheck(question)
    if pre is not None:
        text, tok_in, tok_out = pre, 0, 0
    else:
        cache = _load_cache()
        key = normalize_question(question)
        if key in cache:
            entry = cache[key]
            text, tok_in, tok_out = entry["answer"], 0, 0
            elapsed = time.time() - start
            _STATS["hits"] += 1
            _STATS["saved_input_tokens"] += entry.get("input_tokens", 0)
            _STATS["saved_output_tokens"] += entry.get("output_tokens", 0)
            _STATS["saved_latency_s"] += max(0.0, entry.get("latency_s", 0.0) - elapsed)
        else:
            kb = retrieve_kb(question, k=2)
            llm_start = time.time()
            text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question)
            llm_elapsed = time.time() - llm_start
            cache[key] = {
                "answer": text,
                "input_tokens": tok_in,
                "output_tokens": tok_out,
                "latency_s": round(llm_elapsed, 2),
            }
            _save_cache()
            _STATS["misses"] += 1
    return {
        "question": question,
        "answer": text,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "latency_s": round(time.time() - start, 2),
    }


if __name__ == "__main__":
    questions_path = os.path.join(BASE_DIR, "eval", "questions.txt")
    out_path = os.path.join(BASE_DIR, "results_optimized.json")
    with open(questions_path, encoding="utf-8") as f:
        questions = [q.strip() for q in f if q.strip()]
    results = [answer(q) for q in questions]
    with open(out_path, "w", encoding="utf-8") as out:
        json.dump(results, out, indent=2, ensure_ascii=False)
    print(f"Total questions: {len(results)}")
    print(f"Cache hits:      {_STATS['hits']}")
    print(f"Cache misses:    {_STATS['misses']}")
    print(
        f"Saved vs uncached: {_STATS['saved_input_tokens']} input tokens, "
        f"{_STATS['saved_output_tokens']} output tokens, "
        f"{round(_STATS['saved_latency_s'], 2)}s"
    )
