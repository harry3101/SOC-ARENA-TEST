# SOC Arena

SOC Arena is a FastAPI + React investigation platform. Participants work a kill-chain scenario in the Analyst Console. Operators control phases, locks, and participant access from Ops Command. FastAPI is the only process that talks to the database.

| Surface | Local URL | Role |
| --- | --- | --- |
| Analyst Console | `http://localhost:3000/arena` | Login, telemetry, questions, scoring |
| Ops Command | `http://localhost:3001/ops-command` | Phase start/pause/resume, global lock, participant block |
| API | `http://localhost:8000` | Auth, catalog, grading, ops state, SSE |

Frontend `VITE_API_BASE_URL` stays empty in local development so the Vite proxy can forward `/api` to the backend. Publishable keys, service-role keys, and expected answers never go into the Frontend bundle.

## Architecture

```text
Analyst Console / Ops Command
        |  JWT + /api/*
        v
     FastAPI  ---- service role ---->  Supabase Postgres
        |
        +-- Nagasai questions / answers (story)
        +-- Pratiksha SIEM logs (simulation)
```

When `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` are both set, the API hydrates participants, submissions, scores, ops state, questions, answer keys, hints, and events from Postgres. If those variables are missing, the API stays in memory mode: login, scoring, and ops still work for the current process, but a restart clears them.

Health:

```text
GET http://localhost:8000/health
GET http://localhost:8000/api/health
```

`database.mode` is `supabase` when the service role is configured and reachable, otherwise `memory`.

## Database

Schema files live in `Backend/backend/supabase/`.

| File | Purpose |
| --- | --- |
| `schema.sql` | Tables, indexes, RLS, score triggers, progress/leaderboard views |
| `seed.sql` | Public scenarios, questions, default participant, ops rows, scores |
| `migrations/20261219100000_clean_views.sql` | Aggregated views for databases that already had the older schema |
| `migrations/20261219120000_accounts.sql` | Participant login accounts |
| `migrations/20261219160000_negative_marking.sql` | Allows negative `points_awarded` and totals |

Apply order on a new project:

1. `schema.sql`
2. `migrations/20261219120000_accounts.sql`
3. `migrations/20261219160000_negative_marking.sql`
4. `seed.sql`
5. Catalog publish (`python scripts/publish_catalog.py`) so private answer keys, hints, and SIEM events land in Postgres

`seed.sql` stores public question text only. Expected answers stay in `answer_keys` and are readable by the service role only.

### Entity model

The schema avoids N+1 reads. Startup hydrate uses batched selects.

| Table | Key | Contents |
| --- | --- | --- |
| `participants` | `participant_id` | Analyst identity and avatar |
| `accounts` | `id` | Username, email, password hash, linked participant |
| `scenarios` | `scenario_id` | Scenario metadata and totals |
| `questions` | `(scenario_id, question_id)` | Public prompt, type, marks, phase |
| `answer_keys` | `(scenario_id, question_id)` | Expected answer and evaluation config |
| `hints` | `(scenario_id, question_id, hint_id)` | Optional hint text |
| `events` | `(scenario_id, event_id)` | SIEM / packet records |
| `submissions` | `id` | Every attempt, including negative awards |
| `completed_questions` | `(scenario_id, participant_id, question_id)` | First correct solve |
| `scores` | `(participant_id, scenario_id)` | Trigger rollup from submissions |
| `ops_state` | `scenario_id` | Phase clocks, lock, participant overrides |
| `ops_commands` / `audit_logs` | uuid | Operator audit trail |

Views `participant_progress` and `leaderboard` use aggregated joins.

Backend env (`Backend/backend/.env`):

```env
SUPABASE_URL=https://YOUR_PROJECT.supabase.co
SUPABASE_SERVICE_ROLE_KEY=YOUR_SERVICE_ROLE_KEY
AUTH_JWT_SECRET=replace-with-a-long-random-string
```

Never put the service role key in `Frontend/.env`.

### Catalog publish

`app/db/catalog.py` publishes and hydrates:

- public questions
- private answer keys
- hints
- SIEM events

On API startup with Supabase enabled, FastAPI publishes the local catalog, then hydrates it. Operators can also run:

```bash
cd Backend/backend
python scripts/publish_catalog.py
```

When the database is on, grading reads `answer_keys` and compares the submitted value to the stored expected answer and accepted variants. When the database is off, grading falls back to the local ChallengeEvaluator and log files.

## Authentication

The Analyst Console posts to FastAPI. There is no browser Supabase client.

| Endpoint | Body | Result |
| --- | --- | --- |
| `POST /api/auth/register` | `username`, `email`, `password`, optional `display_name` | Account, participant id, bearer token |
| `POST /api/auth/login` | `login` (username or email), `password` | Same session payload |

Rules:

- Username: 3–32 characters, lowercase letters, digits, `_` or `-`
- Password: at least 8 characters
- Passwords are stored as PBKDF2-SHA256 hashes
- Tokens are HMAC-signed and expire after 24 hours
- Set `AUTH_JWT_SECRET` in production

With Supabase configured, accounts persist in `public.accounts`. Without it, accounts live in process memory.

## SIEM telemetry

The Arena telemetry table shows live packets for the active run. Columns:

- Time
- Severity
- Event
- Host
- Actor
- Packets

The participant view does not show phase, stage, kill-chain stage, or hint labels. Phase scoping still happens internally so the table only lists events for the current Ops phase. Packets appear after Ops Command starts the phase. Severity filters and search still apply.

The investigation event table uses the same **Packets** column name.

## Scoring

Scoring is authoritative on the backend. The UI displays the awarded points and the running total.

### Marks

Inside each phase, required questions use this scale:

| Question | Marks |
| --- | --- |
| Q1 | 2 |
| Q2 | 3 |
| Q3 | 4 |
| Q4 | 5 |
| Q5 | 10 |

SOC-IDS-001 has five phases and 25 required questions, so the required total is **120**. Unphased scenarios use the same scale by question order: first question 2, second question 3, and so on.

An optional sixth question defaults to 10 marks when it is published.

### Attempts and negative marks

Each required question allows **2 free attempts**. Attempt 1 and attempt 2 award:

- full question marks if correct
- 0 if incorrect

From attempt 3 onward, every submission deducts **2 points**, including a late correct solve. Example: a correct answer on attempt 4 for a 10-mark question awards `10 - 2 = 8`.

A completed question awards 0 on later submissions. Totals may go below zero. Submission history shows negative awards in the danger tone.

Optional Q6 questions have **no negative marking**. Wrong attempts stay at 0, and a correct solve awards the question marks with no deduction.

### Optional question unlock

An optional question (`Q006`, or a question marked `optional`) stays locked until both of these are true:

1. Every other question in that phase is solved
2. The phase clock is running or paused and still has time remaining

If the participant finishes the required questions after the phase timer reaches zero, the optional question stays locked. Once unlocked, it stays unlocked for that participant even if the clock later expires.

A locked optional question hides its prompt and answer fields. Submitting to it returns HTTP 423.

The current SOC-IDS-001 story pack contains Q1–Q5 only. The unlock and no-penalty rules are active for any later Q6 / optional rows that include a prompt, answer key, and evidence selector.

## Arena question panel

The investigation panel shows:

- Q1–Q5 chips with 2 / 3 / 4 / 5 / 10 pts
- Phase total out of 24 for SOC-IDS-001
- Free-attempt and negative-mark copy on required questions
- Locked / optional state when a Q6 row exists

## Local run

Backend:

```bash
cd Backend/backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend Analyst Console:

```bash
cd Frontend
npm install
npm run dev
```

Ops Command uses the same Frontend app on port 3001.

After a backend restart, Ops phase state in memory mode returns to idle. Start the phase from Ops Command before expecting packets on the Arena telemetry table.

## File map

| Area | Path |
| --- | --- |
| Auth routes | `Backend/backend/app/api/auth.py` |
| Auth hashing / tokens | `Backend/backend/app/services/auth_service.py` |
| Question submit / unlock | `Backend/backend/app/api/questions.py` |
| Marks and optional rules | `Backend/backend/app/services/question_scoring.py` |
| Catalog publish / hydrate | `Backend/backend/app/db/catalog.py` |
| Database grading | `Backend/backend/app/services/grading_service.py` |
| Schema and seed | `Backend/backend/supabase/` |
| Login UI | `Frontend/src/features/auth/` |
| Telemetry table | `Frontend/src/features/arena/components/SiemLogsPanel.tsx` |
| Question panel | `Frontend/src/features/arena/components/ArenaQuestionsPanel.tsx` |
