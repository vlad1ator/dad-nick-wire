-- Shared 👍 🤯 🔥 reactions for The Dad & Nick Wire.
-- Paste into Supabase → SQL Editor → Run. Then put the project URL and the anon (public) key in site.yml.
-- The anon key ships in the page; these policies are what keep it safe:
-- rows can only hold the three emojis and the two names, and there is nothing else in this table to read.

create table if not exists public.reactions (
  id bigint generated always as identity primary key,
  issue text not null check (issue ~ '^\d{4}-\d{2}-\d{2}$'),
  item_id text not null check (length(item_id) <= 40),
  emoji text not null check (emoji in ('👍', '🤯', '🔥')),
  who text not null check (who in ('dad', 'nick')),
  created_at timestamptz not null default now(),
  unique (issue, item_id, emoji, who)
);

alter table public.reactions enable row level security;

create policy "anyone can read reactions" on public.reactions
  for select to anon using (true);
create policy "anyone can add a reaction" on public.reactions
  for insert to anon with check (true);
create policy "anyone can remove a reaction" on public.reactions
  for delete to anon using (true);
