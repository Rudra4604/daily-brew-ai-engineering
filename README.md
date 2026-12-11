# Daily Brew — Brew Buddy AI Assistant

An AI customer support assistant (**Brew Buddy**) built for **Daily Brew**, engineered to deliver grounded, policy-safe responses while minimizing token usage and latency.

## Project Structure

---------------------------------------------------------------------------------------------
gutbasket/
├── .env                          # Environment variables (GEMINI_API_KEY)
├── .gitignore
├── AGENTS.md
├── AI_NOTES.md
├── README.md
├── ai-logs/
└── part-b-brew-buddy/
    ├── kb/                       # 17 Daily Brew knowledge base files (kb-001.txt to kb-017.txt)
    ├── eval/
    │   ├── questions.txt         # 15 evaluation prompts (normal, medical, off-topic, angry, Hinglish, unanswerable)
    │   └── expected.md           # Expected answer criteria for all 15 questions
    ├── baseline.py               # Baseline: sends the full KB on every request
    ├── optimized.py              # Optimized: zero-token pre-checks + top-2 IDF retrieval
    ├── results_baseline.json     # Baseline evaluation output (15 questions)
    └── results_optimized.json    # Optimized evaluation output (15 questions)
```
---------------------------------------------------------------------------------------------

Optimization Summary:---

Compared to baseline.py (which injects all 17 KB files into every prompt), optimized.py reduces token usage and latency without degrading answer quality:

1. Zero-token Python pre-check (precheck): Intercepts sensitive medical queries (pregnancy, heart conditions, medication) and clearly off-topic queries (e.g., IPL/sports/movies/weather) locally in Python, returning (answer, 0, 0) with zero LLM calls.

2. Top-2 IDF-weighted KB retrieval (retrieve_kb): Scores kb/*.txt files using  inverse-document-frequency weighting, phrase boosts, and an English + Hinglish synonym map (ghar, paani, kitne, chahiye, milegi, fridge, order, delivery, broken, return, etc.), sending only the top 2 most relevant entries.

3. Concise prompt & output cap: Uses a compact system prompt and sets max_output_tokens=120 on gemini-3.5-flash-lite.

---------------------------------------------------------------------------------------------
## Baseline vs. Optimized Comparison

Evaluated across all 15 questions in [questions.txt](part-b-brew-buddy/eval/questions.txt) using `gemini-3.5-flash-lite` (computed from [results_baseline.json](part-b-brew-buddy/results_baseline.json) and [results_optimized.json](part-b-brew-buddy/results_optimized.json)):

| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Baseline | 762.07 | 35.73 | ₹27.03 | 3.24 | 10/15 |
| Mine | 114.47 | 28.13 | ₹8.90 | 0.47 | 14/15 |

**Cost Formula** (using Gemini 3.5 Flash-Lite standard paid-tier rates: `$0.30` / 1M input tokens, `$2.50` / 1M output tokens, at `1 USD = ₹85`):
- `Cost per 1,000 questions (₹) = 1,000 × ((Avg input tokens × $0.30 / 1,000,000) + (Avg output tokens × $2.50 / 1,000,000)) × 85`
  - **Baseline:** `1,000 × ((762.07 × 0.30e-6) + (35.73 × 2.50e-6)) × 85 = ₹27.03`
  - **Mine (cold run):** `1,000 × ((114.47 × 0.30e-6) + (28.13 × 2.50e-6)) × 85 = ₹8.90`

## Setup & Run Instructions

1. **Install dependencies**:
   ```bash
   pip install google-genai python-dotenv
   ```

2. **Configure API key**:
   Create a `.env` file in the project root  with your Gemini API key:
   ```env
   GEMINI_API_KEY=your_api_key_here
   ```

3. **Run Baseline** (from `part-b-brew-buddy/`):
   ```bash
   cd part-b-brew-buddy
   python baseline.py
   ```
   Outputs to `part-b-brew-buddy/results_baseline.json`.

4. **Run Optimized** (from anywhere or `part-b-brew-buddy/`):
   ```bash
   python part-b-brew-buddy/optimized.py
   ```
   Outputs to `part-b-brew-buddy/results_optimized.json`.

->> Daily brew in Dubai:--- To expand Daily Brew into Dubai without duplicating code, I would move all region-specific values—currency (AED), product prices, free-shipping thresholds, delivery SLA windows, phone country prefixes (+971), and reply templates (en/ar)—into a single regions.json config file selected at runtime via a REGION setting (e.g., IN or AE). Both scripts stay completely shared: Part B injects only the active region's catalog and shipping rules into the prompt and prefixes cache keys with the region code (AE:<question>) so AED and INR answers stay separate, while Part C reads the active region's phone prefix, delay threshold, and localized English/Arabic message templates from the same config.

### Cost Optimization: Response Caching (`optimized.py`)

* **What was implemented:** Added normalized question caching (`normalize_question` — lowercased, stripped, and whitespace-collapsed) backed by `response_cache.json`, tracking cache hits, misses, and saved tokens/latency across runs.
* **Why caching was chosen:** Repeated or slightly re-formatted customer FAQs return directly from the local cache without making an LLM API call, reducing repeat token spend and latency while keeping prompt/context trimming intact.
**Measured Caching Impact (15 Evaluation Questions):**
  * **Cold run (empty cache — 12 LLM calls, 3 rule-skipped):** `1,717` input tokens, `433` output tokens, `6.87s` total latency.
  * **Warm run (populated cache — 12 cache hits, 3 rule-skipped):** `0` billed input/output tokens, `~0.01s` total latency (`1,717` input tokens, `433` output tokens, and `6.87s` saved).

--------------------------------------------------------------------------------------------------------------------------------

## Part C: Order Support CLI (`part-c-order-support/`)

A command-line support tool for looking up orders, drafting customer replies, and flagging issues—built using standard Python without external LLM calls.

### How to Run

1. **Generate the dataset (1,000 orders and 6 tickets):**
   ```bash
   python part-c-order-support/generate_data.py

Key Features

1. -->Order Search (Option 1): Search by order_id, customer_phone, or awb to view all orders for that customer sorted newest first.

2. -->Open Tickets & Suggested Replies (Option 2): Lists all open tickets with the customer's relevant order, drafts a status-based reply (packed, shipped, delivered, returned), lets the agent edit the text before confirming send, and closes the ticket in tickets.csv.

3. ->>Flag Reports (Option 3):

Delayed Shipments: Lists shipped orders that are more than 7 days old and not yet delivered.

Repeat Open Tickets: Lists customers who currently have more than 1 open ticket. 
----------------------------------------------------------------------------------------------------------------------------------------------

Fixes Made During Testing
(I) Preserved starter records: Updated generate_data.py so the original sample orders (DB10231–DB10234) and starter tickets (T501–T502) stay untouched when generating synthetic rows.

(II) Dynamic delay days & blank AWBs: Calculated shipment age dynamically from created_at instead of hardcoding delay days, and omitted courier/AWB details when packed orders do not have tracking numbers yet.

(III) Phone format matching: Normalized phone numbers to their last 10 digits across search, ticket matching, and flag reports so 9876500011 and +919876500011 match consistently.

(IV) Order-ID matching in tickets: Checked ticket messages for a mentioned DB order ID belonging to that customer before falling back to their newest order, ensuring replies address the exact order the customer asked about.

------------------------------------------------------------------------------------------------

Scaling to 1,00,000 Orders

(I) How it works today: At 1,000 rows, loading orders.csv and tickets.csv into Python lists and dictionaries is fast and keeps the setup zero-dependency. However, scanning rows on search and rewriting the entire tickets.csv file on every ticket close will slow down at 1,00,000+ orders or with multiple support agents.

(II) What to change at 1,00,000+ orders:

Move to SQLite or PostgreSQL: Query only the matching rows from a database instead of loading all 1,00,000 records into memory at startup.

Add database indexes: Index order_id, awb, customer_phone, and (status, created_at) so order lookups and delayed-shipment checks jump straight to matching records instead of scanning the entire table.

Single-row updates: Update only the closed ticket row in the database rather than rewriting the whole file on every reply.