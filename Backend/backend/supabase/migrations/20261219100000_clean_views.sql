-- Upgrade existing SOC Arena databases to the clean, N+1-free views.
-- Safe to re-run. Does not drop submission history.

alter table public.participants
  add column if not exists avatar_url text;

alter table public.ops_state
  add column if not exists revision integer not null default 1;
alter table public.ops_state
  add column if not exists active_phase integer not null default 1;
alter table public.ops_state
  add column if not exists locked_phase integer;
alter table public.ops_state
  add column if not exists state jsonb not null default '{}'::jsonb;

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

alter table public.ops_commands enable row level security;
revoke all on table public.ops_commands from anon, authenticated;
grant select, insert, update, delete on table public.ops_commands to service_role;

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

grant select on public.participant_progress to service_role;
grant select on public.leaderboard to service_role;
grant select on public.simulation_state to service_role;
