-- SOC Arena seed data (generated from Backend/backend/scenarios)
-- Run AFTER supabase/schema.sql
-- Public metadata only. ChallengeEvaluator + answers.json remain the live grader.

-- ---------------------------------------------------------------------------
-- Scenarios
-- ---------------------------------------------------------------------------
insert into public.scenarios (
  scenario_id, scenario_name, description, difficulty, status, category,
  total_points, total_questions, version, raw
) values
  (
    'SOC-AI-001',
    'AI-Driven Attack Detection in Meetings',
    'Investigate security incidents involving unauthorized AI transcription bots or deepfake avatar manipulation during executive video conferences.',
    'Hard',
    'published',
    'Endpoint Security',
    20,
    2,
    '1.0',
    '{"template_type": "ai_threat_analysis", "execution_mode": null}'::jsonb
  ),
  (
    'SOC-IDS-001',
    '5-Phase Cyber Kill Chain: IDS Compromise & Lateral Pivot',
    'Investigate a strict sequential kill chain that begins with PowerShell scripting automation, compromises an Intrusion Detection System, pivots into internal and application/database tiers, and ends in a data exfiltration attempt.',
    'Medium',
    'published',
    'IDS & Network Intrusion',
    250,
    25,
    '2.0',
    '{"template_type": "ids_compromise_investigation", "execution_mode": "STRICT_SEQUENTIAL_KILL_CHAIN"}'::jsonb
  ),
  (
    'SOC-TEST-001',
    'Suspicious PowerShell Execution Investigation',
    'Investigate telemetry logs to identify a suspicious PowerShell execution, determine the affected endpoint, and trace its parent process ancestry.',
    'Easy',
    'published',
    'Endpoint Security',
    20,
    2,
    '1.0',
    '{"template_type": "process_execution_analysis", "execution_mode": null}'::jsonb
  ),
  (
    'SOC-WEB-001',
    'Web Application Command Injection',
    'Investigate HTTP access logs and command execution telemetry resulting from web application parameter exploitation.',
    'Medium',
    'published',
    'Endpoint Security',
    20,
    2,
    '1.0',
    '{"template_type": "web_attack_analysis", "execution_mode": null}'::jsonb
  )
on conflict (scenario_id) do update set
  scenario_name = excluded.scenario_name,
  description = excluded.description,
  difficulty = excluded.difficulty,
  status = excluded.status,
  category = excluded.category,
  total_points = excluded.total_points,
  total_questions = excluded.total_questions,
  version = excluded.version,
  raw = excluded.raw;

-- ---------------------------------------------------------------------------
-- Public questions (no expected answers)
-- ---------------------------------------------------------------------------
insert into public.questions (
  scenario_id, question_id, phase_id, question_text, question_type, points,
  evidence_refs, status, answer_fields, sort_order, description, raw
) values
  (
    'SOC-AI-001', 'Q001', null,
    'What unauthorized IP address or external origin hosted the suspicious AI meeting bot?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    1,
    'Identify the source IP of the unvetted third-party transcription service joining the conference.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-AI-001', 'Q002', null,
    'What specific user agent string did the malicious participant use to disguise its bot software?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    2,
    'Extract the user agent string associated with the unauthorized meeting tool.',
    '{"difficulty": "Hard"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P01-Q001', 'PHASE-01',
    'Which workstation established the initial foothold during the first stage of the intrusion?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    1,
    'Identify the starting endpoint host from process creation telemetry.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P01-Q002', 'PHASE-01',
    'Which scripting interpreter was executed on WS-014 during the initial activity?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    2,
    'Identify the script host process launched on the workstation.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P01-Q003', 'PHASE-01',
    'Which user account context executed the initial script on WS-014?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    3,
    'Review process ownership and session user fields.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P01-Q004', 'PHASE-01',
    'Which parent process spawned the scripting interpreter on WS-014?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    4,
    'Trace parent-child process lineage in endpoint logs.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P01-Q005', 'PHASE-01',
    'What local credential access or outbound network activity followed the initial script execution?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    5,
    'Correlate initial script launch with subsequent file and network telemetry.',
    '{"difficulty": "Hard"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P02-Q001', 'PHASE-02',
    'What is the destination IP address of the IDS sensor accessed via SSH from WS-014?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    6,
    'Inspect outbound port 22 network connection logs from the initial workstation.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P02-Q002', 'PHASE-02',
    'What username was used to authenticate to IDS-SENSOR-01 via SSH?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    7,
    'Analyze SSH authentication telemetry on the IDS sensor.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P02-Q003', 'PHASE-02',
    'What command line was executed on IDS-SENSOR-01 to locate the alert rule before modifying it?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    8,
    'Review process creation logs on IDS-SENSOR-01 for rule inspection commands.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P02-Q004', 'PHASE-02',
    'Which threshold configuration file on IDS-SENSOR-01 was modified to suppress detection alerts?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    9,
    'Examine file modification events on the sensor for alert suppression changes.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P02-Q005', 'PHASE-02',
    'What command was executed to reload the IDS ruleset without restarting the entire daemon?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    10,
    'Trace service and rule reload commands executed on IDS-SENSOR-01.',
    '{"difficulty": "Hard"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P03-Q001', 'PHASE-03',
    'Which internal server received the SSH connection originating from IDS-SENSOR-01?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    11,
    'Identify the target hostname and IP address in the internal server segment.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P03-Q002', 'PHASE-03',
    'What username authenticated to SRV-INT-01 from 10.20.1.50?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    12,
    'Review remote authentication records on SRV-INT-01.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P03-Q003', 'PHASE-03',
    'What network service and destination port were targeted during the lateral pivot into SRV-INT-01?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    13,
    'Inspect outbound and inbound network connection metadata.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P03-Q004', 'PHASE-03',
    'What shell process was spawned on SRV-INT-01 immediately following successful authentication?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    14,
    'Trace post-authentication process lineage on SRV-INT-01.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P03-Q005', 'PHASE-03',
    'What privileged command was executed via sudo on SRV-INT-01 to modify administrative group membership?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    15,
    'Correlate sudo process creation and group modification telemetry on SRV-INT-01.',
    '{"difficulty": "Hard"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P04-Q001', 'PHASE-04',
    'What database server IP address was accessed from SRV-INT-01?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    16,
    'Identify the target database host connected to from 10.20.2.10.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P04-Q002', 'PHASE-04',
    'Which database account authenticated to DB-SRV-01 from SRV-INT-01?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    17,
    'Review database authentication telemetry on DB-SRV-01.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P04-Q003', 'PHASE-04',
    'What protocol and destination port carried the database connection between SRV-INT-01 and DB-SRV-01?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    18,
    'Check internal network telemetry between the two hosts.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P04-Q004', 'PHASE-04',
    'What SQL statement was executed by the database account to export records on DB-SRV-01?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    19,
    'Inspect database query logs for bulk export statements.',
    '{"difficulty": "Hard"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P04-Q005', 'PHASE-04',
    'Where was the exported file written on DB-SRV-01, and what utility transferred it to SRV-INT-01?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    20,
    'Correlate database file creation logs with remote file transfer events.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P05-Q001', 'PHASE-05',
    'On which host was the exported customer data archived and staged prior to exfiltration?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    21,
    'Identify the host where collected data was staged prior to egress.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P05-Q002', 'PHASE-05',
    'What full tar command and archive file path were used to compress the exported customer data on SRV-INT-01?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    22,
    'Identify local archive or staging activity preceding transfer.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P05-Q003', 'PHASE-05',
    'Which process or utility was executed on SRV-INT-01 to upload the staged archive externally?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    23,
    'Identify the process or utility involved in staging or sending data.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P05-Q004', 'PHASE-05',
    'What external destination IP address, port, and upload URL were targeted during the outbound transfer?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    24,
    'Identify the outbound connection tied to the exfiltration attempt.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P05-Q005', 'PHASE-05',
    'How do the file creation and process termination logs confirm the full archive was exfiltrated, including the exact byte count sent?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    25,
    'Correlate local staging artifacts with outbound network transfers to confirm exfiltration.',
    '{"difficulty": "Hard"}'::jsonb
  ),
  (
    'SOC-TEST-001', 'Q001', null,
    'What is the hostname of the Windows endpoint where suspicious PowerShell execution occurred?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    1,
    'Identify the affected machine by analyzing process creation events for PowerShell.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-TEST-001', 'Q002', null,
    'Which parent process launched PowerShell, and what was its PID?',
    'multi_field', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    2,
    'Trace the execution chain backward to identify the process that spawned the suspicious PowerShell instance.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-WEB-001', 'Q001', null,
    'What URI path was targeted during the command injection attack?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    1,
    'Identify the web application endpoint receiving malicious POST requests.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-WEB-001', 'Q002', null,
    'What system command was appended to the input parameter by the attacker?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    2,
    'Extract the executed OS binary from the process telemetry.',
    '{"difficulty": "Medium"}'::jsonb
  )
on conflict (scenario_id, question_id) do update set
  phase_id = excluded.phase_id,
  question_text = excluded.question_text,
  question_type = excluded.question_type,
  points = excluded.points,
  sort_order = excluded.sort_order,
  description = excluded.description,
  status = excluded.status,
  raw = excluded.raw;

-- ---------------------------------------------------------------------------
-- Default participant + ops rows
-- ---------------------------------------------------------------------------
insert into public.participants (
  participant_id, display_name, username, team_name, status, last_active_at
) values (
  'analyst-01', 'Analyst 01', 'analyst_01', 'Blue Team Alpha', 'active',
  timezone('utc', now())
)
on conflict (participant_id) do update set
  display_name = excluded.display_name,
  username = coalesce(public.participants.username, excluded.username),
  team_name = coalesce(public.participants.team_name, excluded.team_name),
  status = 'active',
  terminated_at = null,
  last_active_at = excluded.last_active_at;

insert into public.ops_state (scenario_id, global_lock, phases, blocked_participant_ids)
values
  ('SOC-AI-001', false, '[]'::jsonb, '{}'),
  ('SOC-IDS-001', false, '[]'::jsonb, '{}'),
  ('SOC-TEST-001', false, '[]'::jsonb, '{}'),
  ('SOC-WEB-001', false, '[]'::jsonb, '{}')
on conflict (scenario_id) do nothing;

insert into public.scores (participant_id, scenario_id, total_points, correct_answers, incorrect_answers)
values ('analyst-01', 'SOC-IDS-001', 0, 0, 0)
on conflict (participant_id, scenario_id) do nothing;

insert into public.audit_logs (actor_type, actor_id, action, scenario_id, detail)
values (
  'system',
  'seed',
  'database_seeded',
  'SOC-IDS-001',
  '{"source":"backend/supabase/seed.sql"}'::jsonb
);
