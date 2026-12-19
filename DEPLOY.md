# Deploy SOC Arena on Render (full stack)

Same behavior as localhost: Nagasai questions + Pratiksha logs, Ops Start gates SIEM, kill-chain phases.

| Service | Render name | Role |
|---------|-------------|------|
| API | `soc-arena-api` | FastAPI + SSE + integrate |
| Web | `soc-arena-web` | Arena + Ops UI (`/ops-command`) |

---

## 1. Push this monorepo to GitHub

Repo must include:

- `Frontend/`
- `Backend/backend/`
- `SOC-ARENA-feature-nagasai-scenario/`
- `SOC-ARENA-feature-prathiksha-simulation/`
- `render.yaml`

Do **not** deploy Frontend alone — the API build runs `integrate_team_packages.py` against both team folders.

---

## 2. Create the Render Blueprint

1. Open [Render Dashboard](https://dashboard.render.com) → **New** → **Blueprint**.
2. Connect GitHub repo `harry3101/SOC-ARENA-TEST` (or your fork).
3. Render reads root `render.yaml` and creates:
   - **soc-arena-api** (Python, `plan: free`)
   - **soc-arena-web** (static CDN — no `plan` field; static sites are not compute plans)
4. Apply / create services.

API env already set in the blueprint:

- `SOC_DEFAULT_SCENARIO_ID=SOC-IDS-001`
- `SOC_AUTO_START_SIMULATION=0` (Ops starts the sim — same as local)

Recommended for multi-user / sleep-proof state (API service only):

1. Create Supabase project → SQL Editor → run `Backend/backend/supabase/schema.sql` then `seed.sql`
2. On **soc-arena-api** set:
   - `SUPABASE_URL`
   - `SUPABASE_SERVICE_ROLE_KEY` (service_role, never on the static site)
3. Redeploy API and confirm `/health` → `database.reachable: true`

See `Backend/backend/supabase/README.md`.

Optional CORS (only if a custom HTTP origin fails):

- `CORS_ORIGINS=https://your-web.onrender.com`

---

## 3. Verify API

After `soc-arena-api` is live:

1. `https://<api>.onrender.com/health` → ok  
2. `https://<api>.onrender.com/api/scenarios` → includes `SOC-IDS-001`

Build runs `Backend/backend/scripts/render_build.sh` which merges Nagasai + Pratiksha and checks `events.jsonl` + `questions.json`.

---

## 4. Verify Frontend

`soc-arena-web` build gets `VITE_API_BASE_URL` from the API service URL automatically (`render.yaml`).

1. Open `https://<web>.onrender.com/` → Arena  
2. Ops (keep private): `https://<web>.onrender.com/ops-command`  
3. In Ops → **Start** when participants are ready (SIEM empty until Start)

If you change the API URL later, **redeploy the web service** so Vite rebuilds with the new `VITE_API_BASE_URL`.

---

## 5. Friend test checklist

1. Share only the **web** URL (not Ops, not API).  
2. You open `/ops-command` → Start.  
3. Kill-chain + phase logs + grading should match localhost.  
4. Render free tier sleeps when idle — first request can take ~30–60s; wake API first if needed.

---

## 6. Local vs Render

| | Local | Render |
|--|-------|--------|
| FE API | empty `VITE_API_BASE_URL` + Vite `/api` proxy, or `http://localhost:8000` | baked API URL from blueprint |
| Ops | `:3001` or `/ops-command` | same site `/ops-command` |
| Integrate | local script / startup | API build + start if artifacts missing |
| Auto-start sim | `0` | `0` |

---

## Common failures

| Symptom | Fix |
|---------|-----|
| API build: missing Nagasai/Pratiksha | Ensure both `SOC-ARENA-feature-*` folders are in the GitHub repo |
| FE still points at localhost | Redeploy web after API URL is known |
| Empty SIEM forever | Ops Start; confirm `SOC_AUTO_START_SIMULATION=0` |
| Scores reset after sleep | Apply schema+seed, set Supabase keys on API only |
| `/ops-command` 404 on refresh | Confirm static rewrite `/* → /index.html` in `render.yaml` |
