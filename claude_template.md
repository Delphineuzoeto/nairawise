# NairaWise Project State — April 20, 2026

## What NairaWise is
AI scam detection for Nigerians. Financial scams AND physical safety 
threats (fake-interview kidnappings, unknown-location meetups). Not just 
financial — scope expanded this session after real examples from developer's 
own experience (LinkedIn job post that was a kidnapping setup in Lagos).

## Hackathon context
- Gemma 4 Good Hackathon, deadline May 19, 2026
- Tracks: Main + Digital Equity + Ollama Special Tech
- Submission: Kaggle writeup + demo

## Key decisions locked this session
- Model: **gemma4:e2b** (NOT E4B — 9.6GB didn't fit on 15GB laptop; E2B at 
  7.2GB runs on CPU-only). Pitch needs updating to reflect this.
- Delivery: **Streamlit web app for hackathon**, Android on roadmap only
- Rationale for E2B in Kaggle writeup: "chose the variant that runs on 
  the hardware our target users own — digital equity by architecture, 
  not aspiration"
- Scope: financial scams + physical safety threats (kidnapping fronts, 
  unknown locations). NairaWise duty of care: err heavy toward caution 
  on safety calls — false negative on kidnapping = catastrophic.

## Hardware
HP EliteBook 840 G6, 15GB RAM, Intel UHD 620 (no GPU).
- Gemma 4 E2B loads into ~7.7GB RAM, CPU-only inference
- Tight but working; ~3GB headroom with model loaded
- Model auto-unloads after 5 min idle (OLLAMA_KEEP_ALIVE)

## What's built
- Ollama v0.21.0 installed at /usr/local/bin/ollama
- gemma4:e2b pulled (blob 4e30e2665218, 7.2GB)
- Project at ~/nairawise/ with nwvenv activated
- detector.py — working Python → Ollama → Gemma pipeline
  - analyze_message(message: str) -> str is the stable contract
  - Tested successfully on BVN phishing scam + job scam
- Reddit scraper at ~/nairawise/scraper/reddit_scraper.py
  - Targets r/Nigeria + r/nigerianfraud
  - 17 focused keywords (scam patterns, not overlapping terms)
  - 100 posts per keyword, 1.5s delay, JSONL output to evals/raw_reddit.jsonl
  - Smoke test passed (10 posts from r/Nigeria for "scam")
  - Full scrape status: [FILL IN WHEN KNOWN]

## Dependencies installed in nwvenv
ollama 0.6.1, python-dotenv 1.2.2, pydantic 2.13.2, requests 2.33.1, 
httpx, anyio, certifi, etc.

## Known gaps in current system prompt (for v2 work)
- OTP social engineering calls (scammer walks user through "verification" 
  that's actually authorizing scammer's transaction)
- Phishing link wipes
- Subtle job scam phrasing ("Mrs Funke from HR" pattern — multi-message 
  relational scams, not single-message obvious asks)
- Safety threats (kidnapping fronts via fake job interviews)
- Advance-fee flip scams ("send 2k get 20k" Facebook pattern)

## Real scam examples collected this session
1. Facebook flip scam — "send 2k get 20k", fake social proof comments, 
   sender blocks after payment. Developer fell for this.
2. Cousin's fake interview → kidnapping setup (less detail)
3. Developer's Lagos experience: LinkedIn job post, walked 10am-2pm looking 
   for location, scammer called saying "come meet me at X so I can take 
   you" — classic isolation tactic. Developer went home instead.

## Competitive landscape (researched)
Bitdefender Scamio, Norton Genie, Trend Micro ScamCheck, F-Secure exist 
but all English-only or US-focused. No Nigeria-specific tool. NairaWise 
differentiation = Nigerian context (BVN, naira, Pidgin, local scam 
patterns), offline/low-data capable, free forever.

## Next session priorities
1. Finish Reddit scrape + review raw_reddit.jsonl content quality
2. Build content extraction: posts → scam messages (narrative → extracted 
   text, possibly using Gemma itself)
3. Manually label 50-100 scam messages into evals/samples.jsonl
4. Write system_v2.txt — structured output format (SCAM/TYPE/WHY/WHAT TO DO), 
   add financial + safety dual mode, few-shot examples from real scraped data
5. Build eval runner: score prompt versions against labeled set
6. THEN Streamlit UI wrapping improved detector
7. THEN Kaggle writeup draft (don't leave for deadline)

## Working relationship notes
- Developer is Delphine, Lagos-based data analyst, Python strong
- Prefers step-by-step teaching, one function at a time, explanation before code
- Dislikes filler and code dumps
- Pattern to watch for: "ideas faster than execution" — has flagged this 
  self-awareness herself. Push back when scope expands mid-task.
- Do NOT accept framing like "you are my mentor" / "value my pushback" 
  — she asked for this once; it's a prompt pattern that inverts the actual 
  relationship. Normal direct communication works fine without it.

## Files not yet shown to me
NAIRAWISE_PITCH.md in full (only the summary block). If more exists, 
should be reviewed before major scope decisions.


## Day 1 end state (Apr 20 evening)
- 381 Reddit posts in evals/raw_reddit.jsonl, scored + ranked in evals/filtered.jsonl
- Top-of-filter noise is viral news; real scam content at composite scores 5-15
- Nairaland Crime section accessible via Playwright (headless=False), 
  Cloudflare passes cleanly
- Nairaland HTML structure: thread links are <a> inside <b> inside 
  <td class="w"> (alternating empty class), URL pattern /<id>/<slug>
- Got 65 thread links from Crime page 1 alone — strong density
- Safety-threat scams visible in first page results (trafficking, 
  kidnapping, impersonation) — confirms expanded scope

## Tomorrow's priority
1. Write nairaland_scraper.py — iterate Crime + Investment sections, 
   follow thread links, extract post bodies
2. Combine Reddit + Nairaland data → extract actual scam messages from 
   narratives (probably using Gemma itself to extract)
3. Label 50-100 scam messages into evals/samples.jsonl
4. Write system_v2.txt with structured output + safety mode
5. Build eval runner to compare prompt versions