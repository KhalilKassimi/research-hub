# Research Hub

**Live:** https://research-hub-blond.vercel.app (API: https://research-hub-api.fly.dev/api/v1/health). The setup is described in [docs/deployment.md](docs/deployment.md).

Search thesis and article platforms in one go (OpenAlex, Toubkal, and more to come), get the most relevant papers, and AI summaries with a citation after every claim. Built for students, Morocco first.

Status: **MVP complete**. One search queries OpenAlex, Semantic Scholar, Toubkal, HAL and theses.fr in parallel, merges and ranks the results, and looks up legal free PDFs on Unpaywall. It has a Postgres cache, a French/English search page, Gemini summaries and syntheses with a citation after every claim, and a reading list saved in the browser that downloads as BibTeX. Arabic comes next.

Semantic Scholar's keyless pool is often saturated (HTTP 429). Set a free `SEMANTIC_SCHOLAR_API_KEY` to use it reliably. Without one, the search just continues with the other sources.

AI output is grounded: the model only sees titles and abstracts, must attach source numbers to every claim, and the server drops any claim without a valid source and renders the citations itself. Papers without an abstract are never sent to the model. The full spec is in [docs/prompt.md](docs/prompt.md).

## Run the backend locally

```bash
cd backend
python -m venv .venv          # Python 3.12
.venv/Scripts/activate        # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
cp .env.example .env          # then fill in the keys
uvicorn app.main:app --reload --port 8000
```

- `GET /api/v1/health` returns `{status, db}`
- `GET /api/v1/search?q=gestion de l'eau&lang=fr` returns `{results, sources_status}`
- `POST /api/v1/summarize {paper_ids, lang}` returns `{summaries: [{paper_id, summary, language, status, references}]}` (cached 30 days)
- `POST /api/v1/synthesize {paper_ids, lang, query}` returns `{synthesis, citations, excluded}`

Use Supabase's **Session pooler** connection string for `SUPABASE_DB_URL`. The direct `db.<ref>.supabase.co` host is IPv6-only.

On Windows, if a code change doesn't seem to take effect, restart uvicorn. Its auto-reload can detect the change and still fail to start the new process.

## Run the frontend locally

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173, proxies /api to the backend on 127.0.0.1:8000
```

For production builds, set `VITE_API_URL` to the backend's public URL. It's not a secret, and no API key is ever sent to the browser.

## Tests

```bash
cd backend && pytest -q      # merge/dedupe, source parsers, citation check
cd frontend && npm test      # BibTeX export
```
