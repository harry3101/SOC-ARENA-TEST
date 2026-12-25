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
    5,
    2,
    '1.0',
    '{"template_type": "ai_threat_analysis", "execution_mode": null}'::jsonb
  ),
  (
    'SOC-IDS-001',
    'Hybrid Attack Chains (v2.0): Phishing-to-Disruption',
    '5-phase hybrid SOC challenge storyline aligned with SOC_Arena_Hackathon_Attack_Chains___Developer_Guide.pdf: (1) Phishing-to-Session Hijack, (2) Exposed Service-to-Lateral Pivot, (3) Secret Staging-to-Encoded Payload with /evidence/backup_helper.conf, (4) Command Tunnel-to-Encrypted Artifact with /evidence/sync_decoder.py keyed from Attack 3, and (5) Data Exfiltration-to-Service Disruption with service-stop triage and host isolation.',
    'Medium',
    'published',
    'IDS & Network Intrusion',
    120,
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
    5,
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
    5,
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
    'string', 2, '[]'::jsonb, 'published',
    '[]'::jsonb,
    1,
    'Identify the source IP of the unvetted third-party transcription service joining the conference.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-AI-001', 'Q002', null,
    'What specific user agent string did the malicious participant use to disguise its bot software?',
    'string', 3, '[]'::jsonb, 'published',
    '[]'::jsonb,
    2,
    'Extract the user agent string associated with the unauthorized meeting tool.',
    '{"difficulty": "Hard"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P01-Q001', 'PHASE-01',
    'Which corporate user account is tied to the compromised session (sess_98f2a) on WS-014?',
    'string', 2, '[]'::jsonb, 'published',
    '[]'::jsonb,
    1,
    'Inspect IdP SignInLogs in Phase 1 to identify the compromised user account.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P01-Q002', 'PHASE-01',
    'Which phishing domain was resolved by chrome.exe on WS-014 before the credential callback?',
    'string', 3, '[]'::jsonb, 'published',
    '[]'::jsonb,
    2,
    'Check DNS query telemetry on WS-014 resolving to external IP 185.220.101.8.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P01-Q003', 'PHASE-01',
    'Which external IP address appeared in the impossible-travel sign-in from Frankfurt, DE 163 seconds later?',
    'string', 4, '[]'::jsonb, 'published',
    '[]'::jsonb,
    3,
    'Correlate IdP SignInLogs for SessionID sess_98f2a using bearer-token authentication.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P01-Q004', 'PHASE-01',
    'Which OAuth AuditLog action confirms the stolen session token (sess_98f2a) was replayed from AS205100?',
    'string', 5, '[]'::jsonb, 'published',
    '[]'::jsonb,
    4,
    'Inspect OAuth AuditLogs for user a.sharma originating from Frankfurt, DE.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P01-Q005', 'PHASE-01',
    'What external email address was set as the forwarding target in the MailboxRuleCreated (ForwardAll) rule?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    5,
    'Analyze MailboxRuleCreated events in OAuth AuditLogs to identify the external forwarding target.',
    '{"difficulty": "Hard"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P02-Q001', 'PHASE-02',
    'Which exposed DMZ host received the edge HTTP POST /api/upload request from 185.220.101.8?',
    'string', 2, '[]'::jsonb, 'published',
    '[]'::jsonb,
    6,
    'Inspect edge HTTP access logs in Phase 2 originating from external IP 185.220.101.8.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P02-Q002', 'PHASE-02',
    'What filename was uploaded via HTTP POST /api/upload (status 200) to WEB-DMZ-01?',
    'string', 3, '[]'::jsonb, 'published',
    '[]'::jsonb,
    7,
    'Examine edge_http POST /api/upload telemetry on WEB-DMZ-01.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P02-Q003', 'PHASE-02',
    'What command line was executed when nginx spawned /bin/sh on WEB-DMZ-01?',
    'string', 4, '[]'::jsonb, 'published',
    '[]'::jsonb,
    8,
    'Review Sysmon process creation telemetry on WEB-DMZ-01 where parent_process_name is nginx.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P02-Q004', 'PHASE-02',
    'Which internal subnet was scanned from 10.20.0.15 in Zeek/NetFlow telemetry?',
    'string', 5, '[]'::jsonb, 'published',
    '[]'::jsonb,
    9,
    'Correlate outbound Zeek NetFlow scan probes originating from WEB-DMZ-01 (10.20.0.15).',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P02-Q005', 'PHASE-02',
    'Which internal host IP accepted the SSH publickey lateral pivot as svc_web from 10.20.0.15?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    10,
    'Review auth_log ssh-publickey authentication telemetry on SRV-APP-04.',
    '{"difficulty": "Hard"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P03-Q001', 'PHASE-03',
    'On which internal server did PowerShell Event Code 4104 execute the ScriptBlock containing $blob?',
    'string', 2, '[]'::jsonb, 'published',
    '[]'::jsonb,
    11,
    'Inspect PowerShell 4104 process creation telemetry in Phase 3.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P03-Q002', 'PHASE-03',
    'Which read-only configuration file was referenced in the PowerShell 4104 ScriptBlock ($cfg)?',
    'string', 3, '[]'::jsonb, 'published',
    '[]'::jsonb,
    12,
    'Check the $cfg path and artifact_file field in the Phase 3 PowerShell 4104 event.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P03-Q003', 'PHASE-03',
    'Which hidden directory on SRV-APP-04 was used to stage stage_env.tmp and the backup archive?',
    'string', 4, '[]'::jsonb, 'published',
    '[]'::jsonb,
    13,
    'Inspect auditd ls and file creation telemetry on SRV-APP-04.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P03-Q004', 'PHASE-03',
    'Which database account authenticated to finance_db on DB-SRV-01 (10.20.4.20) and ran the bulk COPY export?',
    'string', 5, '[]'::jsonb, 'published',
    '[]'::jsonb,
    14,
    'Inspect PostgreSQL authentication and database_query telemetry on DB-SRV-01.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P03-Q005', 'PHASE-03',
    'What is the full file path of the staged 524288000-byte archive created by tar on SRV-APP-04?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    15,
    'Inspect tar file creation telemetry on SRV-APP-04 under /var/lib/.bk_cache/.',
    '{"difficulty": "Hard"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P04-Q001', 'PHASE-04',
    'Which Python decoder script was created and marked executable (chmod +x) on SRV-APP-04?',
    'string', 2, '[]'::jsonb, 'published',
    '[]'::jsonb,
    16,
    'Inspect auditd file creation and chmod process creation telemetry on SRV-APP-04.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P04-Q002', 'PHASE-04',
    'Which external IP address did s3-cdn-sync.example.net resolve to in the Phase 4 DNS A query?',
    'string', 3, '[]'::jsonb, 'published',
    '[]'::jsonb,
    17,
    'Examine DNS A query logs on SRV-APP-04 linked to SessionID sess_98f2a.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P04-Q003', 'PHASE-04',
    'Which DNS TXT query domain carried the encoded RC4 blob referencing evidence/sync_decoder.py?',
    'string', 4, '[]'::jsonb, 'published',
    '[]'::jsonb,
    18,
    'Search Phase 4 dns_query telemetry on SRV-APP-04 where query_type is TXT.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P04-Q004', 'PHASE-04',
    'Which proxy URI path carried the custom SyncClient/2.1 User-Agent header with the RC4 blob?',
    'string', 5, '[]'::jsonb, 'published',
    '[]'::jsonb,
    19,
    'Inspect Proxy GET web_access logs on SRV-APP-04 targeting 203.0.113.80.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P04-Q005', 'PHASE-04',
    'What external destination URI is revealed after decoding the RC4 blob with /evidence/sync_decoder.py and the Phase 3 password?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    20,
    'Run sync_decoder.py using the Proxy/DNS Base64 blob and recovered db_admin password P@ssw0rd_Stag3!.',
    '{"difficulty": "Hard"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P05-Q001', 'PHASE-05',
    'Which external destination IP received the 524288000-byte bulk outbound TCP transfer from SRV-APP-04?',
    'string', 2, '[]'::jsonb, 'published',
    '[]'::jsonb,
    21,
    'Inspect Zeek/NetFlow outbound network_connection telemetry in Phase 5.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P05-Q002', 'PHASE-05',
    'What URI path on s3-cdn-sync.example.net accepted the HTTP 200 POST upload of finance_backup_q4.tar.gz?',
    'string', 3, '[]'::jsonb, 'published',
    '[]'::jsonb,
    22,
    'Inspect Proxy POST web_access telemetry on SRV-APP-04 executed by curl.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P05-Q003', 'PHASE-05',
    'Which backup service on DB-SRV-01 was stopped and disabled by db_admin?',
    'string', 4, '[]'::jsonb, 'published',
    '[]'::jsonb,
    23,
    'Review auditd systemctl process creation events on DB-SRV-01.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P05-Q004', 'PHASE-05',
    'What crontab command cleared scheduled backup jobs on DB-SRV-01?',
    'string', 5, '[]'::jsonb, 'published',
    '[]'::jsonb,
    24,
    'Inspect crontab process creation telemetry executed by db_admin on DB-SRV-01.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-IDS-001', 'P05-Q005', 'PHASE-05',
    'Which IdP containment action revoked a.sharma''s hijacked session (sess_98f2a)?',
    'string', 10, '[]'::jsonb, 'published',
    '[]'::jsonb,
    25,
    'Inspect soc_responder containment api_access telemetry on WS-014.',
    '{"difficulty": "Hard"}'::jsonb
  ),
  (
    'SOC-TEST-001', 'Q001', null,
    'What is the hostname of the Windows endpoint where suspicious PowerShell execution occurred?',
    'string', 2, '[]'::jsonb, 'published',
    '[]'::jsonb,
    1,
    'Identify the affected machine by analyzing process creation events for PowerShell.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-TEST-001', 'Q002', null,
    'Which parent process launched PowerShell, and what was its PID?',
    'multi_field', 3, '[]'::jsonb, 'published',
    '[]'::jsonb,
    2,
    'Trace the execution chain backward to identify the process that spawned the suspicious PowerShell instance.',
    '{"difficulty": "Medium"}'::jsonb
  ),
  (
    'SOC-WEB-001', 'Q001', null,
    'What URI path was targeted during the command injection attack?',
    'string', 2, '[]'::jsonb, 'published',
    '[]'::jsonb,
    1,
    'Identify the web application endpoint receiving malicious POST requests.',
    '{"difficulty": "Easy"}'::jsonb
  ),
  (
    'SOC-WEB-001', 'Q002', null,
    'What system command was appended to the input parameter by the attacker?',
    'string', 3, '[]'::jsonb, 'published',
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
