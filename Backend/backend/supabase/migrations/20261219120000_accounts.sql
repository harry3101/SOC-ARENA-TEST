-- Participant login accounts for /api/auth/register and /api/auth/login.
-- Password hashes only. Frontend never talks to this table.

create table if not exists public.accounts (
  id uuid primary key default gen_random_uuid(),
  username text not null unique
    check (username ~ '^[a-z0-9][a-z0-9_-]{2,31}$'),
  email text not null unique,
  display_name text not null,
  participant_id text not null unique
    references public.participants (participant_id) on delete cascade,
  password_hash text not null,
  created_at timestamptz not null default timezone('utc', now()),
  updated_at timestamptz not null default timezone('utc', now())
);

create index if not exists accounts_email_idx on public.accounts (email);

drop trigger if exists accounts_set_updated_at on public.accounts;
create trigger accounts_set_updated_at
  before update on public.accounts
  for each row execute function public.set_updated_at();

alter table public.accounts enable row level security;
revoke all on table public.accounts from anon, authenticated;
grant select, insert, update, delete on table public.accounts to service_role;
