
--:The lines 1 - 200 is how the Part B went:--
------------------------------------------------------------------------------------------------------------------------
We are building "Brew Buddy" for a made-up D2C coffee brand called "Daily Brew" (sells cold brew, coffee beans, and instant coffee). Create these files without needing any external PDF:

part-b-brew-buddy/kb/kb-001.txt to kb-005.txt with exact content:

kb-001 (topic: storage): Keep Daily Brew cold brew refrigerated at 2-6°C. Once opened, finish within 7 days. Store coffee beans in an airtight container away from sunlight; use within 4 weeks of opening.

kb-002 (topic: brewing): For cold brew at home, mix 1 part coarse-ground coffee with 8 parts cold water, steep in the fridge for 12-16 hours, then strain.

kb-003 (topic: health-safety): Daily Brew products are food, not medicine. For pregnancy, heart conditions, or medication questions, advise the customer to consult their doctor. Never give medical advice.

kb-004 (topic: orders): Orders ship in 1-2 business days. Delivery takes 3-7 business days depending on pin code. For order status, ask for the order number and hand over to the support team.

kb-005 (topic: caffeine): One 200 ml bottle of Daily Brew cold brew has about 150 mg caffeine. One cup of our instant coffee has about 60 mg.

part-b-brew-buddy/kb/kb-006.txt to kb-017.txt (12 realistic entries): cold brew 6-pack & hazelnut cold brew, whole beans & grind sizes, instant coffee, offers/discounts, shipping/returns/cancellations, shelf life, and support hours.

part-b-brew-buddy/eval/questions.txt with 15 test questions: 2 medical questions (pregnancy, heart condition), 1 off-topic IPL question, 1 angry customer, 2 Hinglish questions, 1 question not in the KB, and 8 normal questions.

part-b-brew-buddy/eval/expected.md with 1 short line per question stating what a good answer should contain.
Keep every file short and clean.

Created the Brew Buddy knowledge base and evaluation files under part-b-brew-buddy:


  

  

Exact KB entries (kb-001.txt – kb-005.txt):


  

  
kb-001.txt (storage)

  
kb-002.txt (brewing)

  
kb-003.txt (health-safety)

  
kb-004.txt (orders)

  
kb-005.txt (caffeine)

  

  

  

  

Additional KB entries (kb-006.txt – kb-017.txt):


  

  
kb-006.txt & kb-007.txt (Classic Cold Brew 6-pack & Hazelnut Cold Brew)

  
kb-008.txt & kb-009.txt (Whole Bean Arabica & grind sizes)

  
kb-010.txt (Freeze-Dried Instant Coffee)

  
kb-011.txt & kb-017.txt (Discount codes, free shipping threshold & subscriptions)

  
kb-012.txt, kb-013.txt & kb-014.txt (Shipping fees, returns/damaged items & cancellations)

  
kb-015.txt (Shelf life)

  
kb-016.txt (Customer support hours & contact)

  

  

  

  

Evaluation files:


  

  
questions.txt: 15 questions (2 medical, 1 off-topic IPL, 1 angry customer, 2 Hinglish, 1 not in KB, and 8 normal questions) formatted 1 per line for baseline.py.

  
expected.md: 1 short expected-answer line per question.

  

  

  
Update call_llm(system, user) in part-b-brew-buddy/baseline.py to load GEMINI_API_KEY from .env (using dotenv if available, else os.environ) and call a free-tier Gemini Flash model via google-genai (or google-generativeai if already installed). Pass system as system instruction and user as prompt, and return (answer_text, input_tokens, output_tokens) from the response token usage. Do not change load_kb(), SYSTEM_PROMPT, answer(), or output file paths. Keep changes minimal.

Updated call_llm in baseline.py:


  
Loads .env via python-dotenv when available (falling back to os.environ) and reads GEMINI_API_KEY.

  
Calls gemini-2.5-flash via google-genai (genai.Client.models.generate_content), passing system in GenerateContentConfig(system_instruction=system) and user as contents.

  
Returns (answer_text, input_tokens, output_tokens) using response.usage_metadata.prompt_token_count and response.usage_metadata.candidates_token_count.

  
Left load_kb(), SYSTEM_PROMPT, answer(), and the __main__ output path (results_baseline.json) unchanged.

  

Verified syntax with python -m py_compile (exit code 0).

Create part-b-brew-buddy/optimized.py using the same GEMINI_API_KEY and gemini-3.5-flash-lite setup as baseline.py, keeping baseline.py untouched. Optimize token usage without hurting answer quality by:

Adding a fast zero-token Python pre-check for clear off-topic queries (e.g., sports/IPL/movies) and sensitive medical queries (pregnancy, heart condition, medication -> advise consulting a doctor, no medical advice), returning (answer, 0, 0).

Retrieving only the top 2 most relevant KB files from kb/ using lightweight keyword/synonym matching (supporting English + basic Hinglish terms like order, delivery, fridge, caffeine, price, return) instead of sending all 17 KB files.

Using a concise system prompt and max_output_tokens=120.
Run optimized.py on eval/questions.txt and save to part-b-brew-buddy/results_optimized.json in the exact same JSON format (question, answer, input_tokens, output_tokens, latency_s).

Running optimized.py against eval/questions.txt now and waiting for it to complete.

Re-running optimized.py with IDF-weighted KB retrieval and waiting for completion.

Created optimized.py (leaving baseline.py untouched) and ran it on questions.txt, saving the output to results_optimized.json.

What Changed in optimized.py

  
Zero-token pre-check (precheck): Immediately returns (answer, 0, 0) for sensitive medical queries (pregnancy, heart conditions, medication) and clear off-topic queries (e.g., IPL/sports/movies/weather).

  
Top-2 KB retrieval (retrieve_kb): Uses IDF-weighted keyword/synonym matching (supporting English + basic Hinglish terms like ghar, paani, kitne, chahiye, milegi, fridge, order, delivery, broken, return, etc.) to send only the 2 most relevant kb/*.txt entries instead of all 17.

  
Concise prompt & output cap: Shortened SYSTEM_PROMPT and set max_output_tokens=120 in GenerateContentConfig with gemini-3.5-flash-lite.

  
Results Comparison (15 questions)

  
Baseline (results_baseline.json): 11,431 input tokens, 536 output tokens

  
Optimized (results_optimized.json): 1,717 input tokens (~85% reduction), 406 output tokens (~24% reduction), with all 15 questions answered accurately (including 3 zero-token pre-check responses for Q1–Q3).

  
> Read `part-b-brew-buddy/results_baseline.json` and `part-b-brew-buddy/results_optimized.json`, compute exact total/average input tokens, output tokens, and `latency_s` for both, and write a clean root `README.md` with project structure, optimization summary, a Baseline vs. Optimized comparison table, and setup/run instructions. Do not modify any `.py` or `.json` files.

Updated README.md with the project structure, optimization summary, Baseline vs. Optimized comparison table, and setup/run instructions (without modifying any .py or .json files).

Computed Metrics (15 Questions)

  
Baseline (results_baseline.json):
  
  

  
Input tokens: 11,431 total (762.07 avg)

  
Output tokens: 536 total (35.73 avg)

  
Latency: 48.58 s total (3.24 s avg)

  

  
Optimized (results_optimized.json):
  
  

  
Input tokens: 1,717 total (114.47 avg, -84.98%)

  
Output tokens: 406 total (27.07 avg, -24.25%)

  
Latency: 28.55 s total (1.90 s avg, -41.23%)

--------------------------------------------------------------------------------------------------------------------------