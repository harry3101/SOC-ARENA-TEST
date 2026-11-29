-- Ops persistence + participant avatars for progression bar.
-- Apply after 20261118120000_init_soc_arena.sql

alter table public.participants
  add column if not exists avatar_url text;

comment on column public.participants.avatar_url is
  'Optional participant photo URL or data:image URL used on the attacker progress avatar. Null = robotic default.';

alter table public.ops_state
  add column if not exists revision integer not null default 1;

alter table public.ops_state
  add column if not exists active_phase integer not null default 1;

alter table public.ops_state
  add column if not exists locked_phase integer;

alter table public.ops_state
  add column if not exists state jsonb not null default '{}'::jsonb;

comment on column public.ops_state.state is
  'Full authoritative OpsState JSON used by /api/ops/* and SSE ops channel.';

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
