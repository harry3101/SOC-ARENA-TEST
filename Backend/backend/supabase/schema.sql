-- SOC Arena — clean PostgreSQL schema for Supabase
-- One-shot apply in SQL Editor for a new project.
-- Existing projects: also run migrations/20261219100000_clean_views.sql after this.
--
-- Design:
--   * 3NF entities, explicit FKs, no duplicated answer columns as the source of truth
--   * Leaderboard / progress views use aggregated joins (no per-row correlated subqueries)
--   * FastAPI uses service_role only; browser never talks to Supabase
--   * Story JSON + SIEM JSONL stay the live question/log source; DB persists scores, ops, submissions

create extension if not exists "pgcrypto";

-- ---------------------------------------------------------------------------
-- Helpers
-- ---------------------------------------------------------------------------
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = timezone('utc', now());
  return new;
end;
$$;

-- ---------------------------------------------------------------------------
-- Participants
-- ---------------------------------------------------------------------------
create table if not exists public.participants (
  participant_id text primary key
    check (participant_id ~ '^[a-z0-9][a-z0-9_-]{0,63}$'),
  display_name text not null,
  username text,
  email text,
  team_name text,
  status text not null default 'active'
    check (status in ('active', 'terminated', 'blocked', 'completed')),
  avatar_url text,
  created_at timestamptz not null default timezone('utc', now()),
  last_active_at timestamptz,
  terminated_at timestamptz,
  updated_at timestamptz not null default timezone('utc', now())
);

create index if not exists participants_status_idx
  on public.participants (status);
create index if not exists participants_last_active_idx
  on public.participants (last_active_at desc nulls last);

-- ---------------------------------------------------------------------------
-- Scenarios
-- ---------------------------------------------------------------------------
create table if not exists public.scenarios (
  scenario_id text primary key,
  scenario_name text not null,
  description text not null default '',
  difficulty text not null default 'medium'
    check (difficulty in ('easy', 'medium', 'hard', 'Easy', 'Medium', 'Hard', 'unspecified')),
  status text not null default 'published'
    check (status in ('draft', 'published', 'completed', 'ready')),
  category text not null default 'Endpoint Security',
  total_points integer not null default 0 check (total_points >= 0),
  total_questions integer not null default 0 check (total_questions >= 0),
  version text,
  raw jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default timezone('utc', now()),
  updated_at timestamptz not null default timezone('utc', now())
);

-- ---------------------------------------------------------------------------
-- Questions (public) + private answer keys + hints
-- ---------------------------------------------------------------------------
create table if not exists public.questions (
  scenario_id text not null
    references public.scenarios (scenario_id) on delete cascade,
  question_id text not null,
  phase_id text,
  question_text text not null,
  question_type text not null default 'string',
  points integer not null default 10 check (points >= 0),
  evidence_refs jsonb not null default '[]'::jsonb,
  status text not null default 'published'
    check (status in ('draft', 'validated', 'published')),
  answer_fields jsonb not null default '[]'::jsonb,
  sort_order integer not null default 1,
  description text,
  raw jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default timezone('utc', now()),
  updated_at timestamptz not null default timezone('utc', now()),
  primary key (scenario_id, question_id)
);

create index if not exists questions_published_idx
  on public.questions (scenario_id, status, sort_order);

create table if not exists public.answer_keys (
  answer_key_id text primary key default ('AK-' || gen_random_uuid()::text),
  scenario_id text not null,
  question_id text not null,
  expected_answer jsonb,
  accepted_variants jsonb not null default '[]'::jsonb,
  verification_type text not null default 'exact'
    check (
      verification_type in (
        'exact', 'case_insensitive', 'ip_address', 'numeric',
        'multi_field', 'evidence_based', 'normalized'
      )
    ),
  evidence_refs jsonb not null default '[]'::jsonb,
  points integer not null default 10 check (points >= 0),
  evaluation_config jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default timezone('utc', now()),
  updated_at timestamptz not null default timezone('utc', now()),
  constraint answer_keys_question_fk
    foreign key (scenario_id, question_id)
    references public.questions (scenario_id, question_id)
    on delete cascade,
  constraint answer_keys_question_uniq unique (scenario_id, question_id)
);

create table if not exists public.hints (
  id uuid primary key default gen_random_uuid(),
  scenario_id text not null,
  question_id text not null,
  hint_id text not null,
  hint_text text not null,
  sort_order integer not null default 1,
  penalty integer,
  locked boolean not null default false,
  created_at timestamptz not null default timezone('utc', now()),
  constraint hints_question_fk
    foreign key (scenario_id, question_id)
    references public.questions (scenario_id, question_id)
    on delete cascade,
  constraint hints_question_hint_uniq unique (scenario_id, question_id, hint_id)
);

-- ---------------------------------------------------------------------------
-- Optional SIEM archive (live replay still reads JSONL from disk)
-- ---------------------------------------------------------------------------
create table if not exists public.events (
  id uuid primary key default gen_random_uuid(),
  event_id text not null,
  scenario_id text not null
    references public.scenarios (scenario_id) on delete cascade,
  timestamp timestamptz not null,
  event_type text,
  source_ip text,
  destination_ip text,
  host text,
  username text,
  severity text
    check (
      severity is null
      or lower(severity) in ('informational', 'info', 'low', 'medium', 'high', 'critical')
    ),
  phase_id text,
  process_name text,
  parent_process_name text,
  parent_process_id text,
  message text,
  sequence integer,
  raw_event jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default timezone('utc', now()),
  constraint events_scenario_event_id_uniq unique (scenario_id, event_id)
);

create index if not exists events_scenario_timestamp_idx
  on public.events (scenario_id, timestamp desc);
create index if not exists events_scenario_type_idx
  on public.events (scenario_id, event_type);
create index if not exists events_scenario_severity_idx
  on public.events (scenario_id, severity);

-- ---------------------------------------------------------------------------
-- Submissions, first-solve lock, score rollup
-- ---------------------------------------------------------------------------
create table if not exists public.submissions (
  id uuid primary key default gen_random_uuid(),
  scenario_id text not null
    references public.scenarios (scenario_id) on delete cascade,
  participant_id text not null
    references public.participants (participant_id) on delete cascade,
  question_id text not null,
  submitted_answer jsonb,
  normalized_answer jsonb,
  answer jsonb,
  correct boolean not null default false,
  points_awarded integer not null default 0 check (points_awarded >= 0),
  submitted_at timestamptz not null default timezone('utc', now()),
  evaluated_at timestamptz not null default timezone('utc', now()),
  report jsonb not null default '{}'::jsonb,
  constraint submissions_question_fk
    foreign key (scenario_id, question_id)
    references public.questions (scenario_id, question_id)
    on delete restrict
);

create index if not exists submissions_scenario_participant_idx
  on public.submissions (scenario_id, participant_id, submitted_at);
create index if not exists submissions_question_idx
  on public.submissions (scenario_id, question_id);
create index if not exists submissions_correct_idx
  on public.submissions (scenario_id, participant_id, correct);

create table if not exists public.completed_questions (
  scenario_id text not null
    references public.scenarios (scenario_id) on delete cascade,
  participant_id text not null
    references public.participants (participant_id) on delete cascade,
  question_id text not null,
  points_awarded integer not null default 0 check (points_awarded >= 0),
  completed_at timestamptz not null default timezone('utc', now()),
  primary key (scenario_id, participant_id, question_id),
  constraint completed_questions_question_fk
    foreign key (scenario_id, question_id)
    references public.questions (scenario_id, question_id)
    on delete restrict
);

create table if not exists public.scores (
  score_id uuid primary key default gen_random_uuid(),
  participant_id text not null
    references public.participants (participant_id) on delete cascade,
  scenario_id text not null
    references public.scenarios (scenario_id) on delete cascade,
  total_points integer not null default 0 check (total_points >= 0),
  correct_answers integer not null default 0 check (correct_answers >= 0),
  incorrect_answers integer not null default 0 check (incorrect_answers >= 0),
  updated_at timestamptz not null default timezone('utc', now()),
  constraint scores_participant_scenario_uniq unique (participant_id, scenario_id)
);

create index if not exists scores_leaderboard_idx
  on public.scores (scenario_id, total_points desc, updated_at asc);

-- ---------------------------------------------------------------------------
-- Simulation + ops
-- ---------------------------------------------------------------------------
create table if not exists public.simulation_runs (
  run_id uuid primary key default gen_random_uuid(),
  scenario_id text not null
    references public.scenarios (scenario_id) on delete cascade,
  mode text not null default 'normal'
    check (mode in ('demo', 'normal')),
  status text not null default 'idle'
    check (status in ('idle', 'running', 'paused', 'stopped', 'completed')),
  current_phase text,
  started_at timestamptz,
  phase_started_at timestamptz,
  ends_at timestamptz,
  stopped_at timestamptz,
  duration_seconds integer not null default 900 check (duration_seconds > 0),
  elapsed_seconds integer not null default 0 check (elapsed_seconds >= 0),
  phase jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default timezone('utc', now()),
  updated_at timestamptz not null default timezone('utc', now())
);

create index if not exists simulation_runs_scenario_started_idx
  on public.simulation_runs (scenario_id, started_at desc nulls last);
create unique index if not exists simulation_runs_one_active_per_scenario
  on public.simulation_runs (scenario_id)
  where status = 'running';

create table if not exists public.ops_state (
  scenario_id text primary key
    references public.scenarios (scenario_id) on delete cascade,
  global_lock boolean not null default false,
  phases jsonb not null default '[]'::jsonb,
  blocked_participant_ids text[] not null default '{}',
  revision integer not null default 1,
  active_phase integer not null default 1,
  locked_phase integer,
  state jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default timezone('utc', now())
);

create table if not exists public.ops_commands (
  command_id uuid primary key default gen_random_uuid(),
  scenario_id text not null
    references public.scenarios (scenario_id) on delete cascade,
  action text not null,
  actor_id text,
  detail jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default timezone('utc', now())
);

create index if not exists ops_commands_scenario_idx
  on public.ops_commands (scenario_id, created_at desc);

create table if not exists public.audit_logs (
  audit_id uuid primary key default gen_random_uuid(),
  actor_type text not null default 'system'
    check (actor_type in ('system', 'participant', 'admin', 'simulation', 'internal')),
  actor_id text,
  action text not null,
  scenario_id text,
  participant_id text,
  resource_type text,
  resource_id text,
  detail jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default timezone('utc', now())
);

create index if not exists audit_logs_created_idx
  on public.audit_logs (created_at desc);
create index if not exists audit_logs_scenario_idx
  on public.audit_logs (scenario_id, created_at desc);
create index if not exists audit_logs_participant_idx
  on public.audit_logs (participant_id, created_at desc);

-- ---------------------------------------------------------------------------
-- Triggers
-- ---------------------------------------------------------------------------
drop trigger if exists participants_set_updated_at on public.participants;
create trigger participants_set_updated_at
  before update on public.participants
  for each row execute function public.set_updated_at();

drop trigger if exists scenarios_set_updated_at on public.scenarios;
create trigger scenarios_set_updated_at
  before update on public.scenarios
  for each row execute function public.set_updated_at();

drop trigger if exists questions_set_updated_at on public.questions;
create trigger questions_set_updated_at
  before update on public.questions
  for each row execute function public.set_updated_at();

drop trigger if exists answer_keys_set_updated_at on public.answer_keys;
create trigger answer_keys_set_updated_at
  before update on public.answer_keys
  for each row execute function public.set_updated_at();

drop trigger if exists scores_set_updated_at on public.scores;
create trigger scores_set_updated_at
  before update on public.scores
  for each row execute function public.set_updated_at();

drop trigger if exists simulation_runs_set_updated_at on public.simulation_runs;
create trigger simulation_runs_set_updated_at
  before update on public.simulation_runs
  for each row execute function public.set_updated_at();

drop trigger if exists ops_state_set_updated_at on public.ops_state;
create trigger ops_state_set_updated_at
  before update on public.ops_state
  for each row execute function public.set_updated_at();

create or replace function public.recalculate_score()
returns trigger
language plpgsql
as $$
declare
  v_scenario_id text;
  v_participant_id text;
begin
  v_scenario_id := coalesce(new.scenario_id, old.scenario_id);
  v_participant_id := coalesce(new.participant_id, old.participant_id);

  insert into public.scores as s (
    participant_id, scenario_id, total_points, correct_answers, incorrect_answers, updated_at
  )
  select
    v_participant_id,
    v_scenario_id,
    coalesce(sum(sub.points_awarded), 0)::integer,
    coalesce(count(*) filter (where sub.correct), 0)::integer,
    coalesce(count(*) filter (where not sub.correct), 0)::integer,
    timezone('utc', now())
  from public.submissions sub
  where sub.scenario_id = v_scenario_id
    and sub.participant_id = v_participant_id
  on conflict (participant_id, scenario_id) do update
  set
    total_points = excluded.total_points,
    correct_answers = excluded.correct_answers,
    incorrect_answers = excluded.incorrect_answers,
    updated_at = excluded.updated_at;

  return coalesce(new, old);
end;
$$;

drop trigger if exists submissions_recalculate_score on public.submissions;
create trigger submissions_recalculate_score
  after insert or update or delete on public.submissions
  for each row execute function public.recalculate_score();

-- ---------------------------------------------------------------------------
-- Views — one aggregated join, no per-row correlated subqueries (no N+1)
-- ---------------------------------------------------------------------------
create or replace view public.simulation_state as
select distinct on (scenario_id)
  scenario_id, status, current_phase, started_at, phase_started_at, ends_at,
  mode, updated_at, run_id, elapsed_seconds, duration_seconds, phase
from public.simulation_runs
order by scenario_id, updated_at desc, created_at desc;

create or replace view public.participant_progress as
with completed_agg as (
  select scenario_id, participant_id, count(*)::integer as completed_questions
  from public.completed_questions
  group by scenario_id, participant_id
),
submission_agg as (
  select
    scenario_id,
    participant_id,
    max(submitted_at) as last_submission_at
  from public.submissions
  group by scenario_id, participant_id
)
select
  p.participant_id,
  p.display_name,
  coalesce(p.username, p.display_name) as username,
  p.team_name,
  p.status,
  p.created_at,
  p.last_active_at,
  p.terminated_at,
  p.avatar_url,
  sc.scenario_id,
  coalesce(s.total_points, 0)::integer as total_score,
  coalesce(s.correct_answers, 0)::integer as correct_attempts,
  coalesce(s.incorrect_answers, 0)::integer as incorrect_attempts,
  coalesce(ca.completed_questions, 0)::integer as completed_questions,
  sc.total_questions,
  sc.total_points as total_available_points,
  sa.last_submission_at
from public.participants p
cross join public.scenarios sc
left join public.scores s
  on s.participant_id = p.participant_id
 and s.scenario_id = sc.scenario_id
left join completed_agg ca
  on ca.participant_id = p.participant_id
 and ca.scenario_id = sc.scenario_id
left join submission_agg sa
  on sa.participant_id = p.participant_id
 and sa.scenario_id = sc.scenario_id;

create or replace view public.leaderboard as
select
  scenario_id,
  participant_id,
  display_name,
  username,
  team_name,
  status,
  total_score as score,
  completed_questions,
  total_questions,
  case
    when total_questions > 0
      then round((completed_questions::numeric * 100) / total_questions, 2)
    else 0
  end as completion_percentage,
  last_submission_at,
  rank() over (
    partition by scenario_id
    order by total_score desc, last_submission_at asc nulls last, participant_id asc
  ) as rank
from public.participant_progress
where total_score > 0
   or completed_questions > 0
   or last_submission_at is not null;

-- ---------------------------------------------------------------------------
-- Security
-- ---------------------------------------------------------------------------
alter table public.participants enable row level security;
alter table public.scenarios enable row level security;
alter table public.events enable row level security;
alter table public.questions enable row level security;
alter table public.answer_keys enable row level security;
alter table public.hints enable row level security;
alter table public.submissions enable row level security;
alter table public.completed_questions enable row level security;
alter table public.scores enable row level security;
alter table public.simulation_runs enable row level security;
alter table public.ops_state enable row level security;
alter table public.ops_commands enable row level security;
alter table public.audit_logs enable row level security;

revoke all on table public.participants from anon, authenticated;
revoke all on table public.scenarios from anon, authenticated;
revoke all on table public.events from anon, authenticated;
revoke all on table public.questions from anon, authenticated;
revoke all on table public.answer_keys from anon, authenticated;
revoke all on table public.hints from anon, authenticated;
revoke all on table public.submissions from anon, authenticated;
revoke all on table public.completed_questions from anon, authenticated;
revoke all on table public.scores from anon, authenticated;
revoke all on table public.simulation_runs from anon, authenticated;
revoke all on table public.ops_state from anon, authenticated;
revoke all on table public.ops_commands from anon, authenticated;
revoke all on table public.audit_logs from anon, authenticated;

grant select, insert, update, delete on table public.participants to service_role;
grant select, insert, update, delete on table public.scenarios to service_role;
grant select, insert, update, delete on table public.events to service_role;
grant select, insert, update, delete on table public.questions to service_role;
grant select, insert, update, delete on table public.answer_keys to service_role;
grant select, insert, update, delete on table public.hints to service_role;
grant select, insert, update, delete on table public.submissions to service_role;
grant select, insert, update, delete on table public.completed_questions to service_role;
grant select, insert, update, delete on table public.scores to service_role;
grant select, insert, update, delete on table public.simulation_runs to service_role;
grant select, insert, update, delete on table public.ops_state to service_role;
grant select, insert, update, delete on table public.ops_commands to service_role;
grant select, insert, update, delete on table public.audit_logs to service_role;

grant select on public.participant_progress to service_role;
grant select on public.leaderboard to service_role;
grant select on public.simulation_state to service_role;
