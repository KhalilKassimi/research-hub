# Research Hub — build the MVP (paste this whole prompt into Claude Code)

## What to build
A website for students (worldwide, Morocco first) that helps with research, Master mémoires and PhD theses. A student types a research topic, the site searches thesis/article platforms in parallel, shows the most relevant papers, and AI summarizes each paper + writes one synthesis of the top 5–10 papers, with citations after every claim.

## Stack (do not change)
- Backend: Python 3.12, FastAPI (async), SQLAlchemy, PostgreSQL
- Frontend: React + TypeScript + Vite, Tailwind CSS
- Database: PostgreSQL via *Supabase* (recommended — see Free services below) or Neon free tier
- AI: Google Gemini API, model gemini-3.5-flash-lite (API key from the GEMINI_API_KEY env var — ask me for the key if it is missing, do NOT invent one)
- GitHub: create a public repo KhalilKassimi/research-hub with the gh CLI if it is authenticated; otherwise give me the exact commands to run, and push the initial code there
- Create this repo layout in the current folder:

  research-hub/
    backend/    # FastAPI app, requirements.txt, .env.example
    frontend/   # React + TypeScript + Vite
    docs/       # save this prompt as docs/prompt.md

## Free services / connectors (use these — every one has a free tier, no card)
Prefer these over any paid service. If a service needs an account I do not have, STOP and ask me — do not create accounts alone. All secrets in .env only, never in the frontend bundle, never committed.
- *Supabase (RECOMMENDED — database + auth + storage in one)* — free tier: Postgres 500 MB, 1 GB storage, 50,000 monthly active users for Auth, pgvector included. Use it for the database, for user accounts later, and for storing PDFs. Connection string in SUPABASE_DB_URL; project URL + anon key in SUPABASE_URL / SUPABASE_ANON_KEY (anon key only in the frontend if ever needed — never the service-role key). Alternative if Supabase does not fit: Neon free tier (serverless Postgres).
- *Hosting* — frontend on Vercel (free Hobby tier), backend on Fly.io (free tier) or Railway (free trial credit). Record the final choice in docs/.
- *Auth (phase 2, accounts)* — Supabase Auth (email + Google), free inside the tier above. Do NOT build your own auth.
- *AI summarization* — Gemini API gemini-3.5-flash-lite (free tier 500 req/day, GEMINI_API_KEY). Fallback if the free tier is exhausted: DeepSeek API (DEEPSEEK_API_KEY, cheap paid) or Groq free tier (GROQ_API_KEY, fast inference). Claude Haiku 5.5 (ANTHROPIC_API_KEY) as the quality tier only if I approve the cost.
- *Scholarly APIs* — OpenAlex, Semantic Scholar, Crossref, CORE, Unpaywall, HAL, theses.fr, Toubkal (see Data sources below) — all free; free keys where needed: OpenAlex, Semantic Scholar, CORE.
- *Vector search (semantic search over abstracts)* — Supabase pgvector (already included in Supabase) or Qdrant Cloud free tier (1 GB). Use pgvector first — no extra service. Semantic search is phase 2; in the MVP just enable the pgvector extension.
- *File storage (PDFs, thumbnails)* — Supabase Storage (1 GB free). Do NOT store PDFs in the database as blobs.
- *Email (phase 2, alerts)* — Resend free tier (100 emails/day, RESEND_API_KEY) or Brevo free (300/day). Not needed for the MVP.
- *Analytics (optional)* — PostHog free tier (1M events/month) or Umami (self-hosted, free). Add only if I ask.
- *Error tracking (optional)* — Sentry free tier (5k errors/month, SENTRY_DSN). Add only if I ask.
- *CI* — GitHub Actions (free for public repos): run pytest + the frontend build on every push.

## Data sources (all free, no paid plan)
Search fan-out in parallel, then merge + de-duplicate by DOI (fallback: normalized title), rank by relevance + recency + open-access availability:
1. OpenAlex — https://api.openalex.org/works?search=<q>&per_page=25 — no key needed for basic use (10 req/sec).
2. Semantic Scholar — https://api.semanticscholar.org/graph/v1/paper/search?query=<q>&fields=title,abstract,authors,year,venue,openAccessPdf,externalIds — no key needed to start; be polite and cache.
3. Toubkal (Morocco, national thesis catalogue) — https://toubkal.imist.ma/server/api/discover/search/objects?query=<q> — DSpace 7 REST API, full-text PDFs, FR/AR/EN. No key.
4. HAL (French theses + papers) — https://api.archives-ouvertes.fr/search/?q=<q>&fl=title_s,authFullName_s,producedDate_s,abstract_s,uri_s&rows=25 — keyless. Use docType_s:THESE when the user wants theses only.
5. theses.fr (French national theses) — https://theses.fr/api/v1/theses/recherche/?q=<q>&nombre=25 — keyless, returns JSON.
6. Crossref (DOI enrichment) — https://api.crossref.org/works?query=<q> — no key; put a mailto= address in the User-Agent for the polite pool.
7. CORE (full text) — https://api.core.ac.uk/v3/search/works?q=<q> — needs a FREE API key in the header (CORE_API_KEY env var; ask me if it is missing).
8. Unpaywall (legal free PDF) — https://api.unpaywall.org/v2/<doi>?email=<email> — no key, email only; use it to find the best open-access PDF link per paper.

Do NOT use Google Scholar (no official API, scraping gets blocked). Do NOT invent papers, DOIs, or URLs — every result must come from a real API response, with its source link shown.

## Features (MVP only — nothing else)
1. One search box (FR/AR/EN input). On submit: fan-out to OpenAlex + Semantic Scholar + Toubkal + HAL + theses.fr in parallel (async, 10s timeout each; a failed source must NOT break the others), merge, dedupe, rank, show max 30 results.
2. Per-paper card: title, authors, year, source badge (OpenAlex / Toubkal / HAL / theses.fr / …), abstract (or "no abstract"), open-access PDF link (via Unpaywall) when available, "Summarize" button.
3. Summarization (Gemini Flash-Lite): per-paper short summary (5–8 lines, in the student's language — same language as the query) + one synthesis paragraph across the top 5–10 papers. EVERY claim in a summary/synthesis must carry a citation (paper title + link). If a paper has no abstract, say so — never invent content.
4. No accounts in the MVP. Saved papers in the browser (localStorage). Export the reading list as BibTeX (.bib download).
5. UI in FR first (Moroccan students), with an EN toggle; AR later. Mobile-first, clean, fast.
6. Cache: search results cached in Postgres (query hash → results, 24h); summaries cached per paper (DOI → summary, 30 days). Never call the scholarly APIs live per keystroke — search only on submit.
7. Rate limits: respect each API (OpenAlex 10/s, Crossref 1/s public pool). One request at a time per source, with retries + backoff on 429. If a source returns 429 repeatedly, mark it failed and continue — do not hammer it.

## API contract (backend, /api/v1)
- GET /api/v1/search?q=<topic>&lang=fr|ar|en — returns { results: [{id, title, authors[], year, source, abstract, doi, url, oa_pdf_url, language}], sources_status: {openalex: ok|failed, ...} }
- POST /api/v1/summarize { paper_ids: [...] } — returns { summaries: [{paper_id, summary, language}] }
- POST /api/v1/synthesize { paper_ids: [...] } — returns { synthesis, citations: [...] }
- GET /api/v1/health — returns { status, db: ok|down }

## Data model (Postgres)
- papers (id, doi unique nullable, title, authors jsonb, year, source, abstract, url, oa_pdf_url, language, fetched_at)
- searches (id, query, lang, created_at)
- search_results (search_id, paper_id, rank)
- summaries (paper_id, language, summary, model, created_at) — unique (paper_id, language)
- Enable the pgvector extension in the database (for semantic search in phase 2).

## Rules
- Never invent citations, DOIs, or paper content. If an API fails, mark that source as failed in sources_status and continue with the others.
- Never commit secrets. API keys only in .env (provide .env.example with placeholder names: GEMINI_API_KEY, CORE_API_KEY, SUPABASE_DB_URL, SUPABASE_URL, SUPABASE_ANON_KEY). Never put a key in the frontend bundle.
- Tests: pytest for the search merge/dedupe logic and for the summary-citation check.
- First run: pip install -r backend/requirements.txt, cd frontend && npm install, then start the backend (uvicorn) + frontend (vite dev) and show me the local URLs.
- If anything is missing (Gemini key, CORE key, Supabase project/DB URL, Postgres), STOP and ask me — do not invent keys or silently skip a source. List exactly what is missing.
- Work step by step and show progress: 1) backend skeleton + search fan-out, 2) frontend search UI, 3) summarization, 4) saved list + BibTeX export. Test each step before moving on.

## First command
Start by creating the repo layout above in this folder and the backend skeleton with the /api/v1/search endpoint wired to OpenAlex + Toubkal first. Ask me for the Supabase DB URL and the Gemini API key if they are not in .env. Show me the result, then continue.
