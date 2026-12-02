# Research Hub

Search thesis and article platforms in one go (OpenAlex, Toubkal, and more to come), get the most relevant papers, and AI summaries with a citation after every claim. Built for students, Morocco first.

Status: **MVP step 2**. Search across OpenAlex and Toubkal works end to end, with a Postgres cache and a French/English search page. Summaries and BibTeX export come next. The full spec is in [docs/prompt.md](docs/prompt.md).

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
cd backend && pytest -q
```
