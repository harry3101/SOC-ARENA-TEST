# SOC Arena — Supabase database

PostgreSQL persistence for participants, submissions, scores, ops state, and audit.
FastAPI is the only client. The Frontend never receives the service role key.

Scoring: Q1=2, Q2=3, Q3=4, Q4=5, Q5=10. Each required question allows 2 free attempts. From attempt 3 onward, every submission deducts 2 points. Optional Q6 questions have no negative marking and unlock only after the other questions in the phase are solved with time remaining.

When Supabase is configured, FastAPI publishes and hydrates questions, answer keys, hints, and SIEM events. Grading then reads `answer_keys`. Supabase also stores durable arena state so Render restarts do not wipe scores.

## Entity model (no N+1)

| Entity | Key | Notes |
| --- | --- | --- |
| `participants` | `participant_id` | Analyst identity + avatar |
| `accounts` | `id` | Login username/email + password hash |
| `scenarios` | `scenario_id` | SOC-IDS-001 etc. |
| `events` | `(scenario_id, event_id)` | SIEM packets |
| `questions` | `(scenario_id, question_id)` | Public text only |
| `answer_keys` | `(scenario_id, question_id)` | Private; service_role only |
| `hints` | `(scenario_id, question_id, hint_id)` | Optional |
| `submissions` | `id` | Every attempt |
| `completed_questions` | `(scenario_id, participant_id, question_id)` | First correct solve |
| `scores` | `(participant_id, scenario_id)` | Trigger rollup from submissions |
| `ops_state` | `scenario_id` | Full ops JSON |
| `ops_commands` / `audit_logs` | uuid | Audit |

Views `participant_progress` and `leaderboard` use **aggregated joins**, not correlated subqueries.

Startup hydrate is 3 batched selects (`participants`, `submissions`, `completed_questions`) plus 1 `ops_state` select.

## Create a new Supabase project

1. Go to [https://supabase.com](https://supabase.com) → **New project**
2. Wait until the project is healthy
3. Open **SQL Editor** → **New query**
4. Paste and run **`schema.sql`** (this folder)
5. Run **`migrations/20261219120000_accounts.sql`**
6. Run **`migrations/20261219160000_negative_marking.sql`**
7. Paste and run **`seed.sql`**
8. Publish private catalog rows with `python scripts/publish_catalog.py`
9. Confirm Table Editor shows `participants`, `questions` (31 rows), `ops_state`

If the project already had the older two migrations, skip `schema.sql` table creates and instead run:

1. `migrations/20261219100000_clean_views.sql`
2. `seed.sql`

## Copy API credentials

Supabase → **Project Settings → API**:

| Value | Where it goes |
| --- | --- |
| Project URL | `SUPABASE_URL` |
| `service_role` **secret** | `SUPABASE_SERVICE_ROLE_KEY` |

Never put `service_role` in `Frontend/.env` or Vercel/Render static env.
Use **anon** key nowhere in this app — FastAPI uses service_role server-side.

## Local backend

Edit `Backend/backend/.env` (same folder as `app/`):

```env
SUPABASE_URL=https://YOUR_PROJECT.supabase.co
SUPABASE_SERVICE_ROLE_KEY=eyJ...your-service-role...
```

Restart FastAPI. Then:

```text
GET http://localhost:8000/health
```

Expect `"database": { "mode": "supabase", "reachable": true }`.

## Render (soc-arena-api)

1. Render Dashboard → **soc-arena-api** → **Environment**
2. Add:
   - `SUPABASE_URL` = project URL
   - `SUPABASE_SERVICE_ROLE_KEY` = service_role secret
3. Save → **Manual Deploy** of the API
4. Open `https://<api>.onrender.com/health` and confirm `database.reachable` is true

Do **not** add these vars to `soc-arena-web`.

## Refresh seed after question changes

```bash
python Backend/backend/scripts/generate_supabase_seed.py
```

Then re-run `seed.sql` in the SQL Editor and publish the catalog again.
