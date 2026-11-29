-- SOC Arena seed data (safe for local / demo Supabase projects)
-- Run AFTER migrations/20261118120000_init_soc_arena.sql
-- Private answer literals stay optional; Backend ChallengeEvaluator remains
-- the live grader until answer_keys.expected_answer is published.

-- ---------------------------------------------------------------------------
-- Scenarios
-- ---------------------------------------------------------------------------
insert into public.scenarios (
  scenario_id, scenario_name, description, difficulty, status, category,
  total_points, total_questions, version, raw
) values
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
    '{"template_type":"process_execution_analysis"}'::jsonb
  ),
  (
    'SOC-AI-001',
    'AI-Driven Attack Detection in Meetings',
    'Investigate security incidents involving unauthorized AI transcription bots or deepfake avatar manipulation during executive video conferences.',
    'Hard',
    'published',
    'AI Security',
    20,
    2,
    '1.0',
    '{"template_type":"ai_threat_analysis"}'::jsonb
  ),
  (
    'SOC-WEB-001',
    'Web Application Command Injection',
    'Investigate HTTP access logs and command execution telemetry resulting from web application parameter exploitation.',
    'Medium',
    'published',
    'Web Security',
    20,
    2,
    '1.0',
    '{"template_type":"web_attack_analysis"}'::jsonb
  ),
  (
    'SOC-IDS-001',
    '5-Phase Cyber Kill Chain: IDS Compromise & Lateral Pivot',
    'Investigate a strict sequential kill chain that begins with PowerShell scripting automation, compromises an Intrusion Detection System, pivots into internal and application/database tiers, and ends in a data exfiltration attempt.',
    'Medium',
    'published',
    'IDS & Network Intrusion',
    50,
    5,
    '1.0',
    '{"template_type":"ids_kill_chain","execution_mode":"STRICT_SEQUENTIAL_KILL_CHAIN"}'::jsonb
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
    'SOC-TEST-001', 'Q001', 'PHASE-01',
    'What is the hostname of the Windows endpoint where suspicious PowerShell execution occurred?',
    'string', 10, '[]'::jsonb, 'published',
    '[{"name":"host","label":"Host","type":"text","required":true}]'::jsonb,
    1,
    'Identify the affected machine by analyzing process creation events for PowerShell.',
    '{"difficulty":"Easy"}'::jsonb
  ),
  (
    'SOC-TEST-001', 'Q002', 'PHASE-01',
    'Which parent process launched PowerShell, and what was its PID?',
    'multi_field', 10, '[]'::jsonb, 'published',
    '[
      {"name":"parent_process_name","label":"Parent Process Name","type":"text","required":true},
      {"name":"parent_process_id","label":"Parent Process Id","type":"number","required":true}
    ]'::jsonb,
    2,
    'Trace the execution chain backward to identify the process that spawned the suspicious PowerShell instance.',
    '{"difficulty":"Medium"}'::jsonb
  ),
  (
    'SOC-AI-001', 'Q001', 'PHASE-01',
    'What unauthorized IP address or external origin hosted the suspicious AI meeting bot?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb, 1,
    'Identify the source IP of the unvetted third-party transcription service joining the conference.',
    '{"difficulty":"Medium"}'::jsonb
  ),
  (
    'SOC-AI-001', 'Q002', 'PHASE-01',
    'What specific user agent string did the malicious participant use to disguise its bot software?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb, 2,
    'Extract the user agent string associated with the unauthorized meeting tool.',
    '{"difficulty":"Hard"}'::jsonb
  ),
  (
    'SOC-WEB-001', 'Q001', 'PHASE-01',
    'What URI path was targeted during the command injection attack?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb, 1,
    'Identify the web application endpoint receiving malicious POST requests.',
    '{"difficulty":"Easy"}'::jsonb
  ),
  (
    'SOC-WEB-001', 'Q002', 'PHASE-01',
    'What system command was appended to the input parameter by the attacker?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb, 2,
    'Extract the executed OS binary from the process telemetry.',
    '{"difficulty":"Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'Q001', 'PHASE-01',
    'Verify the initial PowerShell script execution telemetry that established the starting foothold.',
    'string', 10, '[]'::jsonb, 'published',
    '[{"name":"host","label":"Host","type":"text","required":true}]'::jsonb,
    1,
    'Confirm the PowerShell scripting automation that created the attacker foothold before IDS compromise.',
    '{"difficulty":"Easy"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'Q002', 'PHASE-02',
    'Using the initial foothold, trace how the attacker directly accessed the Intrusion Detection System (IDS), modified configurations, or disabled alert rules.',
    'string', 10, '[]'::jsonb, 'published',
    '[{"name":"host","label":"Host","type":"text","required":true}]'::jsonb,
    2,
    'Identify IDS access, configuration changes, or alert-rule tampering that shows defense evasion.',
    '{"difficulty":"Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'Q003', 'PHASE-03',
    'Correlate remote access activity and privilege changes originating from the compromised IDS into the internal server tier.',
    'string', 10, '[]'::jsonb, 'published',
    '[{"name":"destination_host","label":"Destination Host","type":"text","required":true}]'::jsonb,
    3,
    'Track lateral movement from the compromised IDS into internal servers.',
    '{"difficulty":"Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'Q004', 'PHASE-04',
    'Analyze anomalous web requests, elevated database queries, and bulk data access as the attacker pivots across the application and database servers.',
    'string', 10, '[]'::jsonb, 'published',
    '[{"name":"process_name","label":"Process Name","type":"text","required":true}]'::jsonb,
    4,
    'Detect collection and credential abuse on application and database servers.',
    '{"difficulty":"Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'Q005', 'PHASE-05',
    'Identify archive staging and unusual outbound network transfers to confirm the final data exfiltration attempt.',
    'string', 10, '[]'::jsonb, 'published',
    '[{"name":"destination_ip","label":"Destination Ip","type":"text","required":true}]'::jsonb,
    5,
    'Confirm actions on objectives through staging artifacts and outbound exfiltration traffic.',
    '{"difficulty":"Medium"}'::jsonb
  )
on conflict (scenario_id, question_id) do update set
  question_text = excluded.question_text,
  question_type = excluded.question_type,
  points = excluded.points,
  answer_fields = excluded.answer_fields,
  sort_order = excluded.sort_order,
  description = excluded.description,
  status = excluded.status,
  raw = excluded.raw;

-- ---------------------------------------------------------------------------
-- Private answer keys (service_role only)
-- evaluation_config mirrors evidence selectors; expected_answer left null until
-- the trusted question-publishing pipeline writes verified keys.
-- ---------------------------------------------------------------------------
insert into public.answer_keys (
  answer_key_id, scenario_id, question_id, expected_answer, accepted_variants,
  verification_type, evidence_refs, points, evaluation_config
) values
  (
    'AK-SOC-TEST-001-Q001',
    'SOC-TEST-001', 'Q001',
    null,
    '[]'::jsonb,
    'evidence_based',
    '[]'::jsonb,
    10,
    '{
      "evidence_selector": {"event_type":"process_creation","process_name":"powershell.exe"},
      "answer_fields": ["host"]
    }'::jsonb
  ),
  (
    'AK-SOC-TEST-001-Q002',
    'SOC-TEST-001', 'Q002',
    null,
    '[]'::jsonb,
    'evidence_based',
    '[]'::jsonb,
    10,
    '{
      "evidence_selector": {"event_type":"process_creation","process_name":"powershell.exe"},
      "answer_fields": ["parent_process_name","parent_process_id"]
    }'::jsonb
  )
on conflict (scenario_id, question_id) do update set
  verification_type = excluded.verification_type,
  evaluation_config = excluded.evaluation_config,
  points = excluded.points;

-- ---------------------------------------------------------------------------
-- Default participant + ops state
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
  ('SOC-TEST-001', false, '[]'::jsonb, '{}'),
  ('SOC-AI-001', false, '[]'::jsonb, '{}'),
  ('SOC-WEB-001', false, '[]'::jsonb, '{}'),
  ('SOC-IDS-001', false, '[]'::jsonb, '{}')
on conflict (scenario_id) do nothing;

insert into public.scores (participant_id, scenario_id, total_points, correct_answers, incorrect_answers)
values ('analyst-01', 'SOC-TEST-001', 0, 0, 0)
on conflict (participant_id, scenario_id) do nothing;

insert into public.audit_logs (actor_type, actor_id, action, scenario_id, detail)
values (
  'system',
  'seed',
  'database_seeded',
  'SOC-TEST-001',
  '{"source":"backend/supabase/seed.sql"}'::jsonb
);
