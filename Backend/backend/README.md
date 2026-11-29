# SOC Arena Backend

This is the Backend API for SOC Arena.

This README explains how to place this Backend folder with the other folders and run it.

Follow the steps one by one.

## Do not push confidential files

These files are ignored by `.gitignore` and must stay local:

1. evidence_selectors.json
2. scenario_config.json
3. .env and other secret files
4. .venv
5. output folder and generated log files
6. evaluator_events.json
7. local attacker phase-01.json copies

Story and Logs teams keep the real confidential files in their own folders. Backend reads them at runtime.

## What you need

1. This Backend folder
2. Story folder named soc_arena
3. Logs folder named soc-simulation
4. Frontend folder named Frontend
5. Python 3.13
6. Node.js for the Frontend

## Final folder layout

Keep all folders under one parent folder like this:

```text
soc-platform
├── Backend
│   └── backend
├── Frontend
│   └── Frontend
├── soc_arena
│   └── soc arena
└── soc-simulation
    └── simulation
```

The Backend looks for Story and Logs folders next to the Backend folder, inside the same parent folder.

## Step 1. Put folders in the right place

1. Create one main folder, for example D:\soc-platform
2. Put Backend inside it
3. Put Frontend inside it
4. Put soc_arena inside it
5. Put soc-simulation inside it
6. Do not rename the inner folders if possible
7. Story files must stay under soc_arena\soc arena
8. Logs files must stay under soc-simulation\simulation

## Step 2. Check Story folder files

1. Open soc_arena\soc arena\scenarios
2. You should see scenario folders like SOC-TEST-001
3. Inside each scenario folder you need these files:
4. scenario.json
5. questions.json
6. hints.json
7. evidence_selectors.json
8. Also keep src\challenge_engine inside soc_arena\soc arena
9. Backend reads story and scoring from this folder

## Step 3. Check Logs folder files

1. Open soc-simulation\simulation\scenarios
2. For each scenario you need scenario_config.json
3. Open soc-simulation\simulation\src\simulation
4. This is the log generator code
5. Open soc-simulation\simulation\output
6. This is where generated logs are saved
7. Backend reads logs and replay files from this output folder

## Step 4. Install Backend

1. Open PowerShell
2. Go to the backend folder

```powershell
cd D:\soc-platform\Backend\backend
```

3. Create virtual environment

```powershell
python -m venv .venv
```

4. Activate it

```powershell
.\.venv\Scripts\Activate.ps1
```

5. Install packages

```powershell
pip install -r requirements.txt
```

6. Python version used here is 3.13.14
7. Main packages are fastapi, pydantic, uvicorn, PyYAML, and jsonschema

## Step 5. Install Logs folder packages

1. Open a new PowerShell
2. Go to the simulation folder

```powershell
cd D:\soc-platform\soc-simulation\simulation
```

3. Create virtual environment

```powershell
python -m venv .venv
```

4. Activate it

```powershell
.\.venv\Scripts\Activate.ps1
```

5. Install packages

```powershell
pip install -r requirements.txt
```

6. Main packages are PyYAML, jsonschema, pytest, and xmlschema

## Step 6. Generate logs if output is empty

1. Stay in soc-simulation\simulation
2. Keep the virtual environment active
3. Generate logs for all scenarios

```powershell
python scripts\generate_events.py --all
```

4. Or generate one scenario

```powershell
python scripts\generate_events.py --scenario SOC-TEST-001
```

5. Check that output files exist under output\SOC-TEST-001
6. You should see events.jsonl
7. You should see evaluator_events.json
8. You should see phase-01.json

## Codespaces full-project guide

For GitHub Codespaces (Backend + Frontend + ports + `.env`), follow:

`docs/CODESPACES_FULL_PROJECT_SETUP.md`

Also available as HTML: `docs/CODESPACES_FULL_PROJECT_SETUP.html`

## Step 6b. Optional — Supabase database

SOC Arena can persist competition state in Supabase Postgres. Schema and seed
live inside this backend package at `supabase/` and follow
`docs/SOC_Arena_Backend_Engineering_Specification.docx`.

1. Create a Supabase project
2. From `Backend/backend`, run `supabase/migrations/20261118120000_init_soc_arena.sql` in the SQL Editor
3. Run `supabase/seed.sql`
4. Copy `.env.example` to `.env` and set:

```text
SUPABASE_URL=https://YOUR_PROJECT.supabase.co
SUPABASE_SERVICE_ROLE_KEY=YOUR_SERVICE_ROLE_KEY
```

5. `pip install -r requirements.txt` (includes `supabase`)
6. Restart the backend

Without these env vars the API still runs with in-memory state. Never put the
service_role key in the Frontend. Details: `supabase/README.md`.

## Step 7. Install Frontend

1. Open PowerShell
2. Go to the frontend folder

```powershell
cd D:\soc-platform\Frontend\Frontend
```

3. Install packages

```powershell
npm install
```

4. Make sure .env has this line

```text
VITE_API_BASE_URL=http://localhost:8000
```

5. You can also keep this line

```text
VITE_SCENARIO_ID=SOC-TEST-001
```

## Step 8. Start Backend

1. Open PowerShell
2. Go to backend

```powershell
cd D:\soc-platform\Backend\backend
```

3. Activate virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

4. Start the API

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

5. Backend should run on http://localhost:8000
6. Open http://localhost:8000/health
7. You should see status ok

## Step 9. Start Frontend

1. Open another PowerShell
2. Go to frontend

```powershell
cd D:\soc-platform\Frontend\Frontend
```

3. Start the app

```powershell
npm run dev
```

4. Open http://localhost:3000
5. API status should show online

## Step 10. How Backend connects without extra changes

1. Backend config file is app\core\config.py
2. It automatically finds the parent folder
3. It points Story root to soc_arena\soc arena
4. It points Simulation root to soc-simulation\simulation
5. It loads questions and hints from Story folder
6. It loads scoring rules from Story folder
7. It loads generated logs from Logs output folder
8. When simulation starts, it syncs latest story files into the logs scenario folder
9. Then it replays events to the Frontend
10. So Story team and Logs team can update their own folders
11. You normally do not need to edit Backend code after that

## Step 11. If folders are in a different place

1. Before starting Backend, set these two values in PowerShell

```powershell
$env:SOC_STORY_ROOT = "D:\full\path\to\soc arena"
$env:SOC_SIMULATION_ROOT = "D:\full\path\to\simulation"
```

2. Then start Backend as shown in Step 8
3. Use this only if your folders are not in the default place

## Step 12. Quick check after setup

1. Open http://localhost:8000/health
2. Open http://localhost:8000/api/scenarios/SOC-TEST-001
3. You should see the scenario name from Story folder
4. Open http://localhost:8000/api/events?scenario_id=SOC-TEST-001
5. You should see events from Logs folder
6. Open http://localhost:3000
7. Frontend should connect to Backend

## Step 13. Common problems

1. If Frontend says Backend is not working, start Backend first
2. If scenario is missing, check Story scenario folder files
3. If events are missing, generate logs in the Logs folder
4. If Python packages fail, use Python 3.13 and install from requirements.txt
5. If Backend cannot find Story or Logs folders, check the parent folder layout

## Step 14. Important error: API 404 for questions and events

This error can show in the browser console:

```text
GET .../YOUR_8000_URL/api/questions?scenario_id=SOC-TEST-001 404 (Not Found)
GET .../YOUR_8000_URL/api/events?scenario_id=SOC-TEST-001 404 (Not Found)
```

### Why this error happens

1. Frontend reads the Backend address from the `.env` file
2. The value name is `VITE_API_BASE_URL`
3. Sometimes people leave example text like `YOUR_8000_URL`
4. That example text is not a real Backend address
5. So Frontend calls a wrong URL
6. The browser then shows 404 Not Found
7. Questions and events fail to load

### Built-in protection now

1. Backend always serves `/`, `/health`, `/api/health`, and `/api`
2. Unknown paths return a clear JSON hint instead of an empty 404
3. Backend auto-finds local story/logs folders, or falls back to bundled `backend/scenarios`
4. Backend creates needed output folders on startup
5. Frontend ignores bad placeholder values like `YOUR_8000_URL` and falls back to `http://localhost:8000`
6. You should still set a real Backend URL for remote hosts

### How to identify this error

1. Open browser console
2. Look at the failed URL
3. If the URL contains `YOUR_8000_URL`, the `.env` file is wrong
4. If the URL points to Frontend port 3000 for `/api/...`, the API base URL is wrong
5. A correct API URL must point to Backend port 8000

### Wrong URL example

```text
https://some-host-3000.../YOUR_8000_URL/api/questions
```

### Correct URL example

```text
https://some-host-8000.../api/questions?scenario_id=SOC-TEST-001
```

or on local machine:

```text
http://localhost:8000/api/questions?scenario_id=SOC-TEST-001
```

### How to fix this error

1. Make sure Backend is running on port 8000
2. Open Backend health page and confirm it works

```text
http://localhost:8000/health
```

3. Go to Frontend folder
4. Open or create `.env`
5. Set the real Backend address

Local example:

```text
VITE_API_BASE_URL=http://localhost:8000
VITE_SCENARIO_ID=SOC-TEST-001
```

Remote example:

```text
VITE_API_BASE_URL=https://YOUR-REAL-BACKEND-8000-URL
VITE_SCENARIO_ID=SOC-TEST-001
```

6. Do not keep the words `YOUR_8000_URL`
7. Do not add a slash at the end of the URL
8. Stop Frontend
9. Start Frontend again
10. Hard refresh the browser page

### If this error comes again in future

1. First read the failed URL in console
2. Check `.env` value for `VITE_API_BASE_URL`
3. Confirm it is a real Backend address
4. Confirm Backend is running
5. Open `/health` and `/api`
6. Confirm Frontend was restarted after `.env` change
7. Confirm API calls go to Backend host, not Frontend host
8. Then test again

## Short summary

1. Keep Backend, Story, Logs, and Frontend under one parent folder
2. Install Backend packages with Python 3.13
3. Install Logs packages
4. Generate logs if needed
5. Install and start Frontend
6. Start Backend on port 8000
7. Backend will read Story and Logs folders by itself
8. No extra copy step is needed for normal updates
9. If you see API 404 with YOUR_8000_URL, fix Frontend `.env` and restart Frontend
