-- Shared 👍 🤯 🔥 reactions for The Dad & Nick Wire.
-- Applied 2026-12-20 to Supabase project "vlad-personal" (ref bsgpvsoupwrzxzvlwvkg, org vladiator@gmail Org).
-- The project is shared with other personal apps, so the table is prefixed wire_.
-- The publishable key ships in the page; these policies are what keep it safe.

create table public.wire_reactions (
  id bigint generated always as identity primary key,
  issue text not null check (issue ~ '^\d{4}-\d{2}-\d{2}$'),
  item_id text not null check (item_id ~ '^[a-f0-9]{6,40}$'),
  emoji text not null check (emoji in ('👍', '🤯', '🔥')),
  who text not null check (who in ('dad', 'nick')),
  created_at timestamptz not null default now(),
  unique (issue, item_id, emoji, who)
);

alter table public.wire_reactions enable row level security;
create policy "wire: anyone can read" on public.wire_reactions for select to anon using (true);
create policy "wire: anyone can react" on public.wire_reactions for insert to anon with check (true);
create policy "wire: anyone can un-react" on public.wire_reactions for delete to anon using (true);

revoke all on public.wire_reactions from anon, authenticated;
grant select, insert, delete on public.wire_reactions to anon;

-- Spam brake: never more than 20,000 rows.
create or replace function public.wire_reactions_cap() returns trigger
language plpgsql set search_path = '' as $$
begin
  if (select count(*) from public.wire_reactions) >= 20000 then
    raise exception 'wire_reactions is full';
  end if;
  return new;
end $$;
revoke all on function public.wire_reactions_cap() from public, anon, authenticated;
create trigger wire_reactions_cap before insert on public.wire_reactions
  for each row execute function public.wire_reactions_cap();
