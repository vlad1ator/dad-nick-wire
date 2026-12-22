-- Picks and tracks dropped from a phone. NOT APPLIED YET: run this once in the Supabase SQL editor, then
-- set a drop code for each person (bottom of this file), then set `drops: true` in site.yml.
--
-- How strangers are kept out. The page and its key are public, so assume anyone can call anything here.
--   * The public key can READ drops and can't insert, change or delete them. There is no write policy or grant.
--   * The only way in is wire_drop(), which needs that person's drop code. Only a bcrypt hash of it is stored,
--     in a table the public key can't see at all.
--   * 10 wrong codes in 15 minutes locks that person's drops for the rest of the 15 minutes, right code or not.
--   * Links must be https, text is short, and it's shown as plain text, so a drop can't carry a script.
--   * 12 drops per person per week.

create extension if not exists pgcrypto with schema extensions;

create table public.wire_drops (
  id bigint generated always as identity primary key,
  week date not null,
  who text not null check (who in ('dad', 'nick')),
  kind text not null check (kind in ('pick', 'track')),
  title text not null check (char_length(title) between 1 and 120),
  url text not null check (url ~ '^https://[^\s<>"]+$' and char_length(url) <= 500),
  note text not null default '' check (char_length(note) <= 160),
  created_at timestamptz not null default now()
);
create index wire_drops_week on public.wire_drops (week);
alter table public.wire_drops enable row level security;
create policy "wire: anyone can read drops" on public.wire_drops for select to anon using (true);
revoke all on public.wire_drops from anon, authenticated;
grant select on public.wire_drops to anon;

-- Private: row-level security on, no policies, no grants.
create table public.wire_drop_codes (who text primary key check (who in ('dad', 'nick')), hash text not null);
create table public.wire_drop_fails (who text not null, at timestamptz not null default now());
alter table public.wire_drop_codes enable row level security;
alter table public.wire_drop_fails enable row level security;
revoke all on public.wire_drop_codes, public.wire_drop_fails from anon, authenticated;

create function public.wire_drop(p_who text, p_code text, p_week date, p_kind text, p_title text, p_url text, p_note text default '')
returns text language plpgsql security definer set search_path = '' as $$
begin
  if p_who is null or p_who not in ('dad', 'nick') then return 'bad code'; end if;
  perform pg_advisory_xact_lock(hashtext('wire_drop_' || p_who));       -- one at a time, so guesses can't race the counter
  delete from public.wire_drop_fails where at < now() - interval '15 minutes';
  if (select count(*) from public.wire_drop_fails f where f.who = p_who) >= 10 then return 'slow down'; end if;
  if not exists (select 1 from public.wire_drop_codes c where c.who = p_who and c.hash = extensions.crypt(coalesce(p_code, ''), c.hash)) then
    insert into public.wire_drop_fails (who) values (p_who);
    return 'bad code';
  end if;
  if p_week is null or extract(dow from p_week) <> 0 or p_week not between current_date - 7 and current_date + 14 then return 'That week is closed.'; end if;
  if (select count(*) from public.wire_drops d where d.who = p_who and d.week = p_week) >= 12 then return 'That''s 12 drops this week. Enough.'; end if;
  insert into public.wire_drops (week, who, kind, title, url, note)
  values (p_week, p_who, p_kind, btrim(p_title), btrim(p_url), coalesce(btrim(p_note), ''));
  return 'ok';
exception when check_violation or not_null_violation then return 'That link or text isn''t usable.';
end $$;
revoke all on function public.wire_drop(text, text, date, text, text, text, text) from public, authenticated;
grant execute on function public.wire_drop(text, text, date, text, text, text, text) to anon;

-- Set the two drop codes. Three random words each works well: long enough not to guess, easy to type once.
-- Replace the placeholders in the SQL editor. Never commit real codes: this repo is public.
-- insert into public.wire_drop_codes (who, hash) values
--   ('dad',  extensions.crypt('DAD-CODE-HERE',  extensions.gen_salt('bf', 10))),
--   ('nick', extensions.crypt('NICK-CODE-HERE', extensions.gen_salt('bf', 10)))
-- on conflict (who) do update set hash = excluded.hash;

-- Undo a drop: delete from public.wire_drops where id = ...;
-- Undo everything: drop function public.wire_drop; drop table public.wire_drops, public.wire_drop_codes, public.wire_drop_fails;
