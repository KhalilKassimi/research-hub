# Deployment

| Part | Host | URL |
|---|---|---|
| Frontend (React + Vite, `frontend/`) | Vercel, Hobby plan, project `research-hub` | https://research-hub-blond.vercel.app |
| Backend (FastAPI, `backend/`) | Fly.io, app `research-hub-api`, region `fra` | https://research-hub-api.fly.dev |
| Database | Supabase Postgres, Session pooler (eu-central-1) | — |

## Frontend (Vercel)

- Linked to the GitHub repo `KhalilKassimi/research-hub`, root directory `frontend/`. Every push to `main` redeploys it.
- One environment variable: `VITE_API_URL=https://research-hub-api.fly.dev`, the backend's public URL. It's not a secret: no API key is ever in the frontend.

## Backend (Fly.io)

- Built from `backend/Dockerfile` with `backend/fly.toml`. Pushes do **not** redeploy it. Deploy by hand from `backend/`:

  ```powershell
  flyctl deploy --app research-hub-api --ha=false --remote-only
  ```

- One shared 256 MB machine in Frankfurt (`fra`), next to the Supabase database. It stops when idle, and the first request after a pause wakes it in a few seconds.
- `CORS_ORIGINS` lives in `fly.toml` (`[env]`): localhost for development, plus the Vercel domains.
- Secrets are set with `flyctl secrets`, copied from `backend/.env` and never committed: `GEMINI_API_KEY`, `GEMINI_MODEL`, `CONTACT_EMAIL`, `SUPABASE_DB_URL` (Session pooler URL, because the direct host is IPv6-only), `SUPABASE_URL`, `SUPABASE_ANON_KEY`.
- To add a key later, for example Semantic Scholar (this restarts the machine):

  ```powershell
  flyctl secrets set SEMANTIC_SCHOLAR_API_KEY=your-key --app research-hub-api
  ```
