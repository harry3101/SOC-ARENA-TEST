# SOC Arena — Analyst Console (Frontend)

React + TypeScript + Vite participant console and hidden operations console for
the SOC Arena investigation workflow. It integrates with the FastAPI backend for
scenarios, simulation control, live telemetry, questions, hints, answer
submission, progress, leaderboard, and support actions.

The participant console lives at `/arena`. The hidden support/admin console lives
at `/ops-command` and is protected by a local operations-key guard. Legacy paths
(`/dashboard`, `/events`, `/investigation`) redirect to `/arena`; `/support`
redirects to `/ops-command`.

The frontend is display-only for verification and scoring. The backend is the
only authority for timers, phase progression, answer correctness, awarded points,
and progress. No expected answers, answer hashes, analyst conclusions, suspicion
labels, or hidden metadata are shipped in the browser bundle.

## Stack

- Vite 8 + React 19 + TypeScript
- React Router 7
- Tailwind CSS 4
- lucide-react icons
- oxlint

## Local setup

Run from the repository root:

```bash
cd Frontend
npm install
cp .env.example .env
npm run dev
```

The dev server runs at <http://localhost:3000>.

Start the backend first (see the root `README.md`), then optionally the synthetic
attacker:

```bash
# terminal 1 — backend
cd backend && python3 -m uvicorn app.main:app --reload --port 8000

# terminal 2 — synthetic attacker (repository root)
python3 -m attacker.main --scenario SOC-TEST-001

# terminal 3 — frontend
cd Frontend && npm run dev
```

### Environment

`.env.example`:

```env
VITE_API_BASE_URL=http://localhost:8000
VITE_SCENARIO_ID=SOC-TEST-001

# Optional shared access key for the client-side participant login gate.
# This is not backend authentication. Leave empty to accept any non-empty key.
VITE_PARTICIPANT_ACCESS_KEY=

# Optional key for the hidden /ops-command console. Defaults to "ops-command".
# This is a client-side guard, not backend authentication.
VITE_OPS_ACCESS_KEY=
```

| Variable | Required | Purpose |
| --- | --- | --- |
| `VITE_API_BASE_URL` | No | API origin. Defaults to `http://localhost:8000`. |
| `VITE_SCENARIO_ID` | No | Scenario selector. Defaults to `SOC-TEST-001`. |
| `VITE_PARTICIPANT_ACCESS_KEY` | No | Optional shared event key checked by the client-side login gate. Empty accepts any non-empty key. |
| `VITE_OPS_ACCESS_KEY` | No | Client-side gate for `/ops-command`. Defaults to `ops-command`. |

No credentials or database connection strings belong in the frontend.

> `VITE_PARTICIPANT_ACCESS_KEY` and `VITE_OPS_ACCESS_KEY` are client-side gates,
> not backend authentication. Any value compiled into the bundle is readable by
> participants. The backend remains authoritative for identity, scoring, flags,
> and simulation state.

### Scripts

```bash
npm run dev        # development server
npm run typecheck  # TypeScript project build check
npm run lint       # oxlint
npm run build      # typecheck + production bundle
npm run preview    # preview the production bundle
```

## Features

### Participant login and session

- Unauthenticated visitors to `/arena` see a participant login screen before any
  Arena API traffic is issued. The gate wraps `ArenaProvider`, so the console does
  not poll the backend until a session exists.
- Login collects team name, participant ID, and access key. Participant IDs must
  match `^[a-z0-9][a-z0-9_-]{0,63}$`.
- When `VITE_PARTICIPANT_ACCESS_KEY` is set, the access key must match it.
  Otherwise any non-empty key is accepted, which is suitable for local events.
  The login screen states this explicitly.
- Sessions are stored in `localStorage` under `soc-arena.auth-session` with a
  12-hour TTL and expire automatically while the tab stays open. A reload returns
  an authenticated participant directly to the console.
- The authenticated participant ID is written to `soc-arena.participant-id`
  before `ArenaProvider` mounts, so the first request already uses the right
  identity.
- Multiple tabs stay in sync through the `storage` event. Signing out clears the
  session and returns to the login screen.
- The participant header shows the analyst handle, own rank, own points, Top 10
  button, phase indicator, countdown, and LIVE/OFFLINE state. There is no sidebar
  and no support/event/investigation navigation.

### Participant console (`/arena`)

- The page owns the full viewport (`100vh`) and never grows the document. The
  header is fixed-height; the workspace fills the remainder with internal
  scrolling.
- The upper workspace is an exact 50/50 split: phase storyline on the left,
  investigation questions on the right. The lower workspace is a full-width live
  SIEM telemetry table.
- Phase header: `PHASE 02 / 05 — <name>`, phase status dot, and a live `MM:SS`
  countdown. The backend phase name/summary/objectives are used when the backend
  phase index matches the active orchestration phase; otherwise the planned
  five-phase metadata is shown.
- Storyline panel: phase summary, objectives, and attacker milestones. When the
  matching backend phase has live events, the newest events replace the planned
  narrative milestones so the story matches the real telemetry.
- A compact Attacker Progression Bar sits at the top of the Phase & Storyline
  panel: `Recon → Initial Access → Execution → Exfiltration` stage markers, a
  live percentage, and an emerald-to-crimson gradient fill. It is derived from
  the phase's simulated log-event count against its configured log cadence, with
  the local phase clock as a floor so it advances smoothly when logs for the
  active phase are sparse. It adds no extra buttons or clutter.
- Final two minutes: while a phase is actively `RUNNING` (not paused, on a break
  lock, or with access revoked) and `0 < remaining <= 120s`, the header countdown
  turns urgent red and a low-opacity red/blue full-screen tint pulses once at
  each `120s / 100s / 80s / 60s / 40s / 20s` threshold. The overlay is
  `pointer-events-none` at a high `z-index`, fades out after ~1.3s, and never
  blocks clicking or typing. Both the pulse and the countdown glow are disabled
  under `prefers-reduced-motion`.
- Questions panel: point values, solved/unsolved badges, a question switcher,
  single-field or multi-field answer inputs, and a submit action wired to
  `POST /api/questions/{question_id}/submit`. Backend correctness, points, and
  completion are shown inline; there is no local answer comparison.
- SIEM panel: newest-first event table with monospace timestamps/IPs, severity
  pills with counts, keyword search across event type/host/user/IP/message, and
  internal scrolling.
- Forced states:
  - A global break lock renders a non-dismissible full-screen
    `SIMULATION PAUSED — MANDATORY BREAK` overlay.
  - A terminated or blocked account renders a full-screen access-revoked notice
    with no console controls other than sign-out.
- Top 10 button opens a modal with the top ten ranked participants and highlights
  the current analyst, including a pinned row when outside the top ten.
- No API base URL, debug banner, manual refresh, or retry controls are rendered.
  Connection health is shown only through the green `LIVE` / red `OFFLINE` dot.

### Hidden operations console (`/ops-command`)

- Entered through a client-side operations-key gate (`VITE_OPS_ACCESS_KEY`,
  default `ops-command`). The unlock is stored in `sessionStorage` under
  `soc-arena.ops-unlocked`; locking the console clears it.
- Global break lock: confirmed toggle that freezes every participant console and
  pauses the active phase clock. Releasing it resumes the locked phase when one
  was running.
- Simulation engine: demo/normal mode, run, and stop controls call the existing
  `/api/support/run` and `/api/support/stop` endpoints.
- Five phase cards show name, MITRE tag, duration, log delay, event rate,
  `IDLE | RUNNING | PAUSED | COMPLETED`, progress, and start/resume/pause actions.
- Add participant form posts to `/api/support/participants`.
- Ranked account table merges backend participants with local orchestration
  state and shows rank, connection state, account state, points, solved count,
  last activity, and Block / Unblock / Terminate / Reinstate actions.
- Backend-backed actions (`register`, `terminate`, `reinstate`) use the existing
  support API. Global lock, phase runtimes, and `BLOCKED` account state are
  frontend orchestration stubs because the backend has no such endpoints.
- The header has a hamburger (`☰`) toggle that opens a slide-over navigation
  drawer with three local views — **Operations & Phases**, **Participants**, and
  **Manage Team**. Switching views changes only the ops page body; no routes or
  participant navigation are added. The drawer closes on selection, backdrop
  click, or Escape.
- **Manage Team** provides an Add Team Member form (`Name`, `Handle/Username`,
  `Email`, `Role` = `Super Admin` / `Phase Controller` / `Support Moderator`) and
  a roster showing name, email, role badge, `ACTIVE`/`REVOKED` status, and
  role-change / revoke / restore actions. It uses a local roster service stored
  under `soc-arena.admin-team` (seeded with a local `ops-command` Super Admin),
  shaped like an API service so it can be swapped for FastAPI admin/auth
  endpoints. It is separate from the client-side ops access key.
- The Participants section header has an **Export to Excel** button. It downloads
  `soc-arena-participants-YYYY-MM-DD.csv` (Excel-compatible, UTF-8 BOM) with
  `Rank`, `Handle / Team Name`, `Email / ID`, `Total Points`, `Solved Questions
  Count`, `Account Status`, `Connection Status`, and `Last Active Timestamp`.
  Because SheetJS/xlsx is not a dependency, the permitted CSV fallback is used;
  `Email / ID` uses `ParticipantOverride.email` when present, otherwise the
  participant ID.

### Simulation control

- Start/stop controls live in the hidden operations console and call
  `POST /api/support/run` and `POST /api/support/stop` (which wrap the existing
  simulation start/stop flow).
- Phase name, mode, remaining time, and phase progress on the participant console
  are derived from the orchestration phase view and backend status payload.
- The ops countdown is derived locally from the last phase transition, so tabs
  render the same clock without every tab writing shared state each second.
- Live stream status is tracked internally; participants see only the
  LIVE/OFFLINE indicator.
- The participant storyline never exposes the old attacker emoji progress bar or
  simulation controls.

### Correct-answer celebration

- A correct backend submission triggers canvas confetti, a short success toast,
  and an optional three-note Web Audio chime.
- Sound preference is stored under `soc-arena.celebration-sound` and honored on
  load. The legacy header sound toggle is no longer rendered in the participant
  console; the preference can still be set through the celebration context by any
  future control.
- The confetti and toast respect `prefers-reduced-motion`; audio failures or
  blocked autoplay are ignored so celebrations never block submission.
- Celebration is only triggered by `response.correct` from the backend, never by
  local answer comparison.

### Layout and legacy views

- `/` and the legacy `/dashboard`, `/events`, and `/investigation` paths redirect
  to `/arena`; `/support` redirects to `/ops-command`.
- The legacy `AppShell`, sidebar, header, Home dashboard, event explorer, and
  investigation pages remain in the repository but are no longer routed. Their
  feature services and normalized payload types are still used by `/arena` and
  `/ops-command`.
- On narrow screens the participant header wraps and the console remains a fixed
  viewport; the upper split stays 50/50 rather than stacking.

### Live event stream

- Subscribes to `GET /api/stream?scenario_id=...` (SSE events: `connected`,
  `simulation`, `event`, `progress`).
- Incoming events are deduplicated by id and merged in timestamp/sequence order.
- Falls back to polling `GET /api/events` when the stream is not open.
- No synthetic fallback events are generated in the browser.

### Event explorer (legacy, unrouted)

- The full event explorer component still exists under `src/features/events` and
  loads data from `GET /api/events?scenario_id=...`, but `/events` now redirects
  to `/arena`.
- The participant console intentionally exposes only the compact live SIEM table
  with severity pills and keyword search. The old filter drawer, timestamp sort,
  pagination, raw JSON inspection, and copy-to-clipboard controls are not part of
  the participant experience.
- Feature services and normalized event types are still shared with `/arena`.

### Investigation questions and hints

- Questions come from `GET /api/questions?scenario_id=...`.
- `string` answers render a single input; `multi_field` answers render inputs from
  backend-provided field definitions (labels, placeholders, help, required flags,
  text/number/textarea types).
- Answers are submitted to `POST /api/questions/{question_id}/submit`; the UI
  displays backend-reported correctness, points, total score, completion, and
  feedback.
- The participant console shows the question switcher, point values,
  solved/unsolved state, and the answer form in the upper-right panel. Completed
  questions cannot be re-submitted.
- Hints remain available through the existing investigation feature/hook but are
  not rendered in the reduced participant workspace.
- After submission, questions, progress, and leaderboard are re-fetched from the
  backend.

### Phase brief (merged phase view)

- The participant storyline uses the backend phase name, description, index, and
  objectives when the backend phase index matches the active orchestration phase.
- When it does not match, the planned five-phase metadata supplies the narrative
  so the console always has a coherent phase brief.
- Milestones use live backend events for the matching phase and planned milestones
  only for non-matching phases.
- A live `MM:SS` countdown follows the locally derived orchestration clock.

### Score, progress, and leaderboard

- Score, completed questions, remaining questions, and completion percentage come
  from `GET /api/progress?scenario_id=...&participant_id=...`.
- Leaderboard entries come from
  `GET /api/leaderboard?scenario_id=...&participant_id=...`.
- The backend marks the active participant with `is_current_participant`.
- No local scoring, answer comparison, or point calculation exists in React.

### Participant identity

- Identity comes from the login session. There is no free-form participant
  selector in the header anymore.
- The authenticated participant ID is persisted under
  `soc-arena.participant-id` and used for questions, submissions, progress, and
  leaderboard highlighting.
- Changing identity requires signing out and signing in again. The previous
  leaderboard fallback that silently switched IDs has been removed so an
  authenticated participant is never impersonated automatically.
- An unknown or unregistered participant ID can produce explicit backend 404s or
  empty states. Those remain visible rather than being auto-corrected.

### App shell and resilience

- Routes are lazy-loaded and wrapped in `Suspense`.
- An app-level `ErrorBoundary` catches render failures so one broken view cannot
  blank the console.
- `/arena` mounts its own `AuthProvider` → `AuthGate` → `ArenaProvider` →
  `CelebrationProvider` chain inside `ParticipantLayout`, so the participant
  console never mounts the legacy `AppShell`, sidebar, or header.
- `/ops-command` mounts only the hidden ops page behind `OpsGate`; the ops state
  provider lives at the app root so the lock and phase state stay available to
  both consoles.
- API failures render explicit inline errors. The participant console deliberately
  omits manual refresh/retry controls; connection health is conveyed by the
  header status dot.

### Connection handling

- A green `LIVE` / red `OFFLINE` dot in the participant header reflects the
  Arena API connection state.
- When the API is unreachable, existing data is retained with inline explanatory
  errors instead of fabricated fallback data.
- Question, progress, and leaderboard failures surface inline errors rather than
  silently switching participants or guessing scores.
- SSE stream disconnects fall back to REST polling; participants see only the
  status dot, not transport-level detail.

## API integration

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/scenarios/{scenario_id}` | Scenario metadata |
| `POST` | `/api/simulation/start` | Start a run (`demo` or `normal`) |
| `POST` | `/api/simulation/stop` | Stop the active run |
| `GET` | `/api/simulation/status?scenario_id={id}` | Authoritative clock and phase state |
| `GET` | `/api/stream?scenario_id={id}` | SSE live updates |
| `GET` | `/api/events?scenario_id={id}` | Scenario event list |
| `GET` | `/api/events/{event_id}` | Optional event detail enrichment |
| `GET` | `/api/questions?scenario_id={id}&participant_id={pid}` | Questions and answer field shapes |
| `GET` | `/api/questions/{question_id}/hints` | Hints for a question |
| `POST` | `/api/questions/{question_id}/submit` | Backend answer verification and scoring |
| `GET` | `/api/progress?scenario_id={id}&participant_id={pid}` | Score, completion, submissions |
| `GET` | `/api/leaderboard?scenario_id={id}&participant_id={pid}` | Backend-scored standings |
| `GET` | `/api/support/overview?scenario_id={id}` | Ops overview: simulation, totals, participants |
| `GET` | `/api/support/logs?lines={n}` | Support log snapshot |
| `POST` | `/api/support/run` | Ops simulation runner start (demo/normal) |
| `POST` | `/api/support/stop` | Ops simulation runner stop |
| `POST` | `/api/support/participants` | Ops add participant |
| `POST` | `/api/support/participants/{pid}/terminate` | Terminate account |
| `POST` | `/api/support/participants/{pid}/reinstate` | Reinstate account |
| `POST` | `/api/support/participants/{pid}/reset` | Reset participant progress |

The operations console uses only these existing support endpoints. Global break
lock, five-phase runtime state, local `BLOCKED` account status, and the ops access
gate have no backend endpoint and are implemented as frontend orchestration.

Submission payloads:

```json
{ "answer": "FLAG{192.168.1.50}", "participant_id": "analyst-01" }
```

```json
{ "answer": { "parent_process_name": "cmd.exe", "parent_process_id": 2200 } }
```

`participant_id` is always the authenticated participant from the login session.

Submission response (normalized flexibly):

```json
{
  "correct": true,
  "points_awarded": 100,
  "total_score": 100,
  "question_completed": true,
  "message": "Optional backend feedback"
}
```

The normalizer also accepts common alternatives such as `is_correct`,
`awarded_points`, `new_total_score`, `completed`, and `feedback`.

### API behavior assumptions

- The backend returns JSON over HTTP.
- CORS allows the frontend origin (`http://localhost:3000` by default).
- Simulation timing and phase progression are server-authoritative and persisted
  in SQLite.
- Answer fields are provided by the backend for `multi_field` questions via
  `answer_fields`, `answer_schema`, `fields`, `inputs`, or `expected_inputs`.
- Submission responses must include a correctness signal (`correct` or
  `is_correct`). If absent, the UI shows an explicit integration error instead of
  guessing.
- Progress should include score, completed questions, and total questions.
  Completion percentage is derived from counts only when the backend omits it.

## Security and privacy

- No answer keys, expected answers, answer hashes, analyst conclusions, suspicion
  labels, classifications, or hidden metadata are rendered.
- Event and question payloads pass through a display sanitizer as defense in
  depth, even though the backend is responsible for not sending sensitive fields.
- No frontend scoring, answer comparison, or point calculation. Answer
  correctness and points come only from the backend submission response.
- No database connection from the browser.
- The participant login gate is client-side only. It improves event flow and
  reduces accidental API traffic, but it is not an authorization boundary. Do not
  reuse `VITE_PARTICIPANT_ACCESS_KEY` as a secret; treat it as a public event
  code.
- The `/ops-command` gate is also client-side only. `VITE_OPS_ACCESS_KEY` is
  compiled into the bundle and must not be treated as a backend secret. It hides
  the console from participants; it is not an authorization boundary. Any
  deployment needing real admin security must add backend authentication.
- Global break lock, phase runtimes, and local `BLOCKED` status live in
  `localStorage` and sync across tabs via `BroadcastChannel`. They are
  operational stubs, not backend-enforced state.
- No fake events, questions, hints, or scores are included in the shipped UI.
- When the API is unreachable, the console shows an inline error and retains the
  last successful data instead of falling back to fabricated values.

## Project structure

```text
Frontend/
├── src/
│   ├── app/
│   │   ├── OpsGate.tsx         client-side /ops-command access guard
│   │   ├── AuthGate.tsx        login gate around the participant providers
│   │   ├── ErrorBoundary.tsx   app-level render boundary
│   │   ├── routes.tsx          participant routes, ops route, legacy redirects
│   │   └── providers/          Arena, Auth, Celebration, Ops state + contexts
│   ├── components/
│   │   ├── layout/             ParticipantLayout + legacy shell/header components
│   │   └── ui/                 button, badge, card, feedback, progress bar
│   ├── features/
│   │   ├── arena/              participant console header, storyline (with
│   │   │                       attacker progression bar), questions, SIEM table,
│   │   │                       overlays (incl. urgency pulse), Top 10 modal,
│   │   │                       phase + progression hooks
│   │   ├── ops/                planned phase metadata, phase clock, shared types,
│   │   │                       nav drawer, operations/participants/team views,
│   │   │                       admin-team + participant-export services
│   │   ├── auth/               login screen + session validation service
│   │   ├── celebration/        confetti canvas + success chime
│   │   ├── dashboard/          legacy mission dashboard components (unrouted)
│   │   ├── events/             legacy explorer components and services (unrouted)
│   │   ├── investigation/      question service, answer form, hints, selection
│   │   ├── leaderboard/        standings service and types
│   │   ├── progress/           score/progress service and types
│   │   ├── simulation/         clock, progress, and control components
│   │   └── support/            support console hook + service
│   ├── lib/                    config, formatting, sanitization, normalize/*
│   ├── pages/                  ArenaPage, OpsCommandPage, NotFoundPage, legacy pages
│   ├── services/               shared API client
│   └── types/                  shared API/domain types
├── .env.example
└── README.md
```

Each active feature owns its components, service, and hooks. Pages compose
features and never contain API plumbing; the two new consoles keep all backend
calls in the existing feature services.

## Verification performed

Validated with TypeScript, oxlint, a production build, and browser checks against
the local FastAPI backend:

- Participant login gate renders before the console, validates team name,
  participant ID, and access key, and stores a 12-hour session.
- `/arena` owns a fixed `100vh` layout: header height is fixed, the workspace
  splits exactly 50/50 vertically, the upper half splits exactly 50/50 into
  storyline and questions, and the SIEM table fills the lower half. The document
  does not scroll; each panel scrolls internally.
- Participant header shows `SOC ARENA`, `PHASE 02 / 05 — <name>`, phase status,
  live `MM:SS` countdown, handle, rank, points, Top 10 button, and green `LIVE`
  status.
- Top 10 modal lists the backend top ten and highlights the current analyst with
  a pinned row when outside the top ten.
- SIEM panel renders newest-first events with severity pills/counts, monospace
  timestamps/IPs, keyword search, and internal scrolling.
- Answer submission reaches
  `POST /api/questions/Q001/submit`; an incorrect answer returns backend
  feedback, `+0 PTS`, and leaves the score and solved count unchanged.
- No sidebar, Support Console/Event Explorer/Investigation tabs, API base URL,
  debug banner, or manual refresh/retry controls appear in the participant
  console. No console errors were produced.
- `/ops-command` shows the operations-key gate. A wrong key is rejected; the
  default key unlocks the console and persists in `sessionStorage`.
- Ops console renders the global lock card, simulation runner, five phase cards
  with duration/log delay/rate/status, add-participant form, and a ranked
  participant table with connection/account state and Block/Unblock/Terminate/
  Reinstate actions.
- Engaging the global lock shows a confirmation, flips the ops header to
  `GLOBAL LOCK`, and immediately renders the non-dismissible
  `SIMULATION PAUSED — MANDATORY BREAK` overlay in the participant console tab.
  Releasing it removes the overlay.
- Starting phase 02 on the ops console updates the participant header to
  `PHASE 02 / 05 — PRIVILEGE ESCALATION` with `RUNNING`; pausing updates both
  consoles to `PAUSED` and freezes the countdown.
- Blocking `analyst-01` renders the full-screen `ANALYST SESSION BLOCKED` notice;
  unblocking removes it.
- Terminating `analyst-01` calls the backend terminate endpoint and renders the
  full-screen `ACCOUNT TERMINATED` notice; reinstating restores the account and
  clears the notice.
- Legacy redirects were verified: `/`, `/dashboard`, `/events`, and
  `/investigation` land on `/arena`; `/support` lands on `/ops-command`.
- Ops state was reset to defaults after testing and `analyst-01` was reinstated.

Commands run successfully:

```bash
npm run typecheck
npm run lint
npm run build
```

## Known limitations

- The backend exposes only one scenario phase (`PHASE-01 SSH Brute Force`) and
  one question (`Q001`). Phases 2–5 and their milestones are planned presentation
  and admin metadata, merged with backend data when indexes match.
- The backend has no global lock, per-phase timer control, or native `BLOCKED`
  account API. Those are frontend orchestration stubs persisted in
  `localStorage` and synced with `BroadcastChannel`.
- `/ops-command` uses a client-side operations key because the backend has no
  admin authentication endpoint.
- Manage Team is a local roster (`soc-arena.admin-team`) until the backend exposes
  admin/auth endpoints; it does not create real backend accounts or gate the
  client-side ops key. The participant export uses the CSV fallback because
  SheetJS/xlsx is not installed.
- The backend emits events for only one phase today, so attacker progression for
  other phases is driven by the local phase clock rather than live phase logs.

## Branch

Development branch: `feature/sahil-dashboard`
