# Research Hub

Search thesis and article platforms in one go (OpenAlex, Toubkal, and more to come), get the most relevant papers, and AI summaries with a citation after every claim. Built for students, Morocco first.

Status: **MVP step 1**. The backend search fan-out (OpenAlex + Toubkal) with a Postgres cache is working. The frontend, summaries and BibTeX export come next. The full spec is in [docs/prompt.md](docs/prompt.md).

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

## Tests

```bash
cd backend && pytest -q
```
