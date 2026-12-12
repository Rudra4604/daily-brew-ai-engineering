# AGENTS.md — Daily Brew AI Engineering

Operational guide and repository guardrails for AI coding agents working on the Daily Brew take-home project.

---

## Repository Map

| Path | Purpose |
| :--- | :--- |
| [part-b-brew-buddy/](part-b-brew-buddy/) | Brew Buddy FAQ assistant (`baseline.py`, `optimized.py`), 17 KB files (`kb/`), 15-question eval (`eval/`), and saved benchmark JSONs. |
| [part-c-order-support/](part-c-order-support/) | Interactive Order Support CLI (`order_support.py`), deterministic data generator (`generate_data.py`), `orders.csv`, and `tickets.csv`. |
| [README.md](README.md) | Project overview, Baseline vs. Optimized metrics/cost comparison, setup instructions, Part C docs, and Dubai/UAE scaling design. |
| [AI_NOTES.md](AI_NOTES.md) | Engineering notes, design trade-offs, and AI-assisted development reflections. |
| [ai-logs/](ai-logs/) | Session transcripts and development logs, including the raw Antigravity transcript (`raw-antigravity-chat.md`). |

---

## Quick Commands

```bash
# 1. Install Part B dependencies (Part C uses Python stdlib only)
pip install google-genai python-dotenv

# 2. Run Part B baseline (execute from part-b-brew-buddy/ due to relative paths)
cd part-b-brew-buddy && python baseline.py

# 3. Run Part B optimized assistant (reads .env, uses response_cache.json)
python part-b-brew-buddy/optimized.py

# 4. Regenerate Part C synthetic data (1,000 orders + 6 tickets, preserves starter rows)
python part-c-order-support/generate_data.py

# 5. Launch Part C interactive Order Support CLI
python part-c-order-support/order_support.py
```

---

## Core Guardrails

### Part B (`part-b-brew-buddy/`)

* **Keep `baseline.py` as control:** Do not add pre-checks, retrieval filtering, or caching to `baseline.py`; keep it sending the full `kb/` for fair comparison.
* **Preserve safety & grounding:** Never give medical advice (pregnancy, heart conditions, medication must advise consulting a doctor) and never invent facts outside `kb/`.
* **Protect resilience & config:** Keep `GEMINI_API_KEY` loaded from `.env`/`os.environ`, `automatic_function_calling` disabled, and `503`/`429` exponential backoff + `gemini-2.5-flash-lite` fallback intact.
* **Preserve benchmark outputs:** Do not overwrite `results_baseline.json` or `results_optimized.json` unless explicitly re-running an evaluation.

### Part C (`part-c-order-support/`)

* **Preserve starter rows:** Keep sample orders `DB10231`–`DB10234` and starter tickets `T501`–`T502` intact at the top of `orders.csv` and `tickets.csv`.
* **Normalize phone lookups:** Match customer phones by their last 10 digits so `9876500011` and `+919876500011` resolve identically across search, tickets, and flag reports.
* **Resolve referenced orders first:** When drafting ticket replies, check for a `DB\d+` order ID in the ticket message belonging to that customer before falling back to their latest order.
* **Compute delays dynamically:** Calculate elapsed days from `created_at` at runtime rather than hardcoding delay durations.

### Verification & Git Hygiene

* **Verify after edits:** Run `python -m py_compile` on modified Python scripts and a quick non-interactive smoke check before finishing.
* **Never commit secrets:** Keep `.env`, API keys (`AIza...`), and local cache/temp artifacts out of git commits and public logs; redact keys if exporting transcripts.
* **Respect scope:** Only modify files explicitly requested for the task and keep benchmark JSONs, CSVs, and documentation synchronized only when asked.
