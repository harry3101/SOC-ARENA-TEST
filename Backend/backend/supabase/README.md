# SOC Arena — Supabase database

PostgreSQL schema for SOC Arena, based on
`docs/SOC_Arena_Backend_Engineering_Specification.docx` and the live FastAPI /
Frontend contracts.

## What lives where

| Store | Responsibility |
| --- | --- |
| **Supabase Postgres** | Participants, scenarios, events, public questions, private answer keys, submissions, scores, simulation runs, ops state, audit logs |
| **Story folder (`soc_arena`)** | Authoring source for scenario / question / hint / evidence-selector files |
| **Logs folder (`soc-simulation`)** | Generated SIEM JSONL / evaluator events |
| **Frontend** | Display only — talks to FastAPI (`VITE_API_BASE_URL`), never to Supabase |

The backend is the scoring authority. Frontend scores are never trusted.

## Create the database

1. Create a project at [supabase.com](https://supabase.com)
2. Open **SQL Editor**
3. Run `migrations/20261118120000_init_soc_arena.sql`
4. Run `seed.sql`
5. Project **Settings → API** — copy:
   - Project URL
   - `service_role` key (**server only** — never put this in the Frontend)

Or with the CLI from this backend folder (`Backend/backend`):

```bash
cd Backend/backend
supabase link --project-ref YOUR_PROJECT_REF
supabase db push
# then run supabase/seed.sql in the SQL Editor (or psql)
```

## Backend env

In this same backend folder (`.env` next to `app/`):

```env
SUPABASE_URL=https://YOUR_PROJECT.supabase.co
SUPABASE_SERVICE_ROLE_KEY=YOUR_SERVICE_ROLE_KEY
```

Restart FastAPI. When both vars are set, arena scoring state persists in
Supabase. Without them, the API keeps in-memory state (local demo mode).

## Tables (engineering spec §2)

| Table | Spec § | Purpose |
| --- | --- | --- |
| `participants` | 2.1 | Analyst identities + status |
| `scenarios` | 2.2 | Investigation scenarios |
| `events` | 2.3 | Synthetic SIEM telemetry (`unique(scenario_id, event_id)`) |
| `questions` | 2.4 | Public questions only |
| `answer_keys` | 2.5 | **Private** expected answers / evaluation config |
| `hints` | — | Optional public hints |
| `submissions` | 2.6 | Every answer attempt |
| `completed_questions` | 2.6 / 6 | First correct solve (no double-award) |
| `scores` | 2.7 | Authoritative score rollup (trigger-maintained) |
| `simulation_runs` | 2.8 | Authoritative clock / phase history |
| `ops_state` | — | Full ops lock/phases JSON for `/api/ops/*` + SSE |
| `ops_commands` | — | Audit trail of ops lock/phase/block actions |
| `participants.avatar_url` | — | Optional photo for progress-bar avatar (else robotic) |
| `audit_logs` | 8 | Submission / admin / system audit trail |

### Views

| View | Purpose |
| --- | --- |
| `participant_progress` | Progress join for APIs / support |
| `leaderboard` | Ranked standings from scores |
| `simulation_state` | Latest run snapshot per scenario |

## Security

- RLS enabled on every table; **no** anon/authenticated policies.
- `answer_keys` is revoked from `anon` / `authenticated` — only `service_role`.
- Frontend must never receive expected answers, hashes, or evaluation config.
- Use the **service_role** key only inside FastAPI.

## Compatibility notes

- Story JSON files remain the live question/grader source until the trusted
  question-publishing pipeline writes fully into `questions` + `answer_keys`.
- Seed inserts public question metadata + evidence-based `evaluation_config`
  for `SOC-TEST-001`; `expected_answer` stays null until validated keys are published.
- Submission inserts use column `correct` (maps to spec `is_correct`) so the
  existing Backend repository keeps working.
