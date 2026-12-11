AI Notes:---

 Mistake 1: Irrelevant hex color code inside a customer complaint
- What AI did: Added `#DB4821` inside line 4 of 'eval/questions.txt'
("My order still hasn't arrived after 10 days, this is ridiculous—where is my package?").

- Why it was a problem: An angry customer asking about a late delivery would not randomly include a color hex code, which makes the test data unrealistic.

- How I fixed it: Removed `#DB4821` from line 4 of 'eval/questions.tx' so the complaint reads cleanly.
-------------------------------------------------------------------------------------------

 Mistake 2: Used a deprecated model name (`gemini-2.5-flash`)

- What AI did: Hardcoded `gemini-2.5-flash` inside `call_llm` in `baseline.py`.
- Why it was a problem: Running `baseline.py` failed immediately with `404 NOT_FOUND` because `models/gemini-2.5-flash` is no longer available to new API keys.
- How I fixed it: Replaced `gemini-2.5-flash` with `gemini-3.5-flash-lite` as recommended by the API error message, and re-ran `baseline.py` cleanly.

-------------------------------------------------------------------------------------------
 Mistake 3: Suggested placing `.env` inside a subfolder in `README.md`

- What AI did: Recommended creating `.env` either in the project root or inside `part-b-brew-buddy/` in the setup instructions.
- Why it was a problem: Scattering `.env` files across subdirectories fragments secret configuration for future parts (such as Part C) and increases the risk of untracked or accidentally committed key files if a subfolder isn't covered the same way.
- How I fixed it: Kept `.env` strictly in the repository root and updated `README.md` so setup instructions point only to the root `.env` file.


-------------------------------------------------------------------------------------------

## Decision Made Against the AI's Suggestion

### Kept Zero-LLM Rule-Based Logic + CSV Files in Part C (Instead of Using an LLM or SQLite)

- **What AI suggested:** During Part C design, the AI initially suggested using an LLM call to draft customer ticket replies and migrating the CSV files to a SQLite database right away.
- **Why I decided against it:**
  1. **Zero-LLM reply templates:** Customer support replies for `packed`, `shipped`, `delivered`, and `returned` orders depend on structured order fields (`order_id`, status, elapsed days, courier, AWB). Deterministic Python templates generate accurate, editable replies instantly with zero API latency, zero token cost, and no hallucination risk.
  2. **Keeping CSVs for the 1,000-row dataset:** At 1,000 orders and 6 tickets, plain CSVs keep the repository transparent, easy for reviewers to inspect directly, and runnable with standard Python without database migrations—while the SQLite/PostgreSQL + indexing strategy is documented in `README.md` for scaling beyond 1,00,000 orders.