-- Jarvis: one private table and three small functions. Safe to run again. phone/setup.mjs fills in your email and the key.
-- Only the account below, signed in, can read or change the table. No other sign-in works.
create sequence if not exists public.phone_rev;
create table if not exists public.phone_docs (
  user_id uuid not null references auth.users(id) on delete cascade,
  col text not null check (length(col) <= 40),
  id text not null check (length(id) between 1 and 100),
  data jsonb,
  gone boolean not null default false,
  rev bigint not null default 0,
  primary key (user_id, col, id)
);
create index if not exists phone_docs_rev on public.phone_docs (user_id, rev);
create or replace function public.phone_bump() returns trigger language plpgsql security definer set search_path = '' as $$
begin new.rev := nextval('public.phone_rev'); return new; end $$;
revoke all on function public.phone_bump() from public, anon, authenticated;
drop trigger if exists phone_bump on public.phone_docs;
create trigger phone_bump before insert or update on public.phone_docs for each row execute function public.phone_bump();

alter table public.phone_docs enable row level security;
alter table public.phone_docs force row level security;
revoke all on public.phone_docs from anon, authenticated;
revoke all on sequence public.phone_rev from anon, authenticated;
grant select, insert, update on public.phone_docs to authenticated;
drop policy if exists phone_owner on public.phone_docs;
create policy phone_owner on public.phone_docs for all to authenticated
  using ((select auth.uid()) = user_id and (select auth.jwt()->>'email') = '__EMAIL__')
  with check ((select auth.uid()) = user_id and (select auth.jwt()->>'email') = '__EMAIL__');

-- The laptop has a key of its own. With it, it can read and answer what you asked Jarvis, and send the screenshot you asked for. Nothing else.
-- Only a fingerprint of the key is stored here. To cut the laptop off: delete from phone_private.feed_key;
create schema if not exists phone_private;
revoke all on schema phone_private from public, anon, authenticated;
create table if not exists phone_private.feed_key (hash text primary key);
revoke all on phone_private.feed_key from public, anon, authenticated;
delete from phone_private.feed_key;
insert into phone_private.feed_key values ('__KEY_HASH__');

create or replace function public.phone_feed(k text, docs jsonb) returns integer language plpgsql security definer set search_path = '' as $$
declare d jsonb; n integer := 0; c integer; who uuid;
begin
  if not exists (select 1 from phone_private.feed_key f where f.hash = encode(sha256(convert_to(coalesce(k, ''), 'UTF8')), 'hex')) then
    raise exception 'not allowed' using errcode = '42501';
  end if;
  select u.id into who from auth.users u where u.email = '__EMAIL__';
  if who is null then raise exception 'no account yet'; end if;
  if jsonb_typeof(docs) is distinct from 'array' or jsonb_array_length(docs) > 60 then raise exception 'bad list'; end if;
  for d in select * from jsonb_array_elements(docs) loop
    if not coalesce(d->>'col' = 'lists/know' and d->>'id' = 'jarvisshot', false)
      or jsonb_typeof(d->'data') is distinct from 'object' or length(d->>'data') > 300000 then raise exception 'bad record'; end if;
    insert into public.phone_docs as p (user_id, col, id, data) values (who, d->>'col', d->>'id', d->'data')
      on conflict (user_id, col, id) do update set data = excluded.data, gone = false
      where p.gone or (p.data - 'at') is distinct from (excluded.data - 'at');
    get diagnostics c = row_count; n := n + c;
  end loop;
  return n;
end $$;
revoke all on function public.phone_feed(text, jsonb) from public, anon, authenticated;
grant execute on function public.phone_feed(text, jsonb) to anon;

create or replace function public.phone_ideas(k text) returns jsonb language plpgsql security definer set search_path = '' as $$
begin
  if not exists (select 1 from phone_private.feed_key f where f.hash = encode(sha256(convert_to(coalesce(k, ''), 'UTF8')), 'hex')) then
    raise exception 'not allowed' using errcode = '42501';
  end if;
  return coalesce((select jsonb_agg(jsonb_build_object('id', p.id, 'title', left(p.data->>'title', 6000), 'st', p.data->>'st', 'sentAt', p.data->'sentAt', 'kind', p.data->>'k', 'ctx', left(p.data->>'ctx', 12000)) order by p.rev)
    from public.phone_docs p join auth.users u on u.id = p.user_id
    where u.email = '__EMAIL__' and p.col = '' and not p.gone and p.data->>'k' in ('idea', 'ask') and p.data->>'st' in ('sent', 'work')), '[]'::jsonb);
end $$;
create or replace function public.phone_idea(k text, idea text, answer jsonb) returns integer language plpgsql security definer set search_path = '' as $$
declare n integer; a jsonb;
begin
  if not exists (select 1 from phone_private.feed_key f where f.hash = encode(sha256(convert_to(coalesce(k, ''), 'UTF8')), 'hex')) then
    raise exception 'not allowed' using errcode = '42501';
  end if;
  select coalesce(jsonb_object_agg(e.key, e.value), '{}'::jsonb) into a from jsonb_each(answer) e where e.key in ('st', 'reply', 'workAt', 'doneAt');
  if coalesce(a->>'st', '') not in ('work', 'ask', 'done') or length(a::text) > 4000 then raise exception 'bad answer'; end if;
  update public.phone_docs p set data = p.data || a from auth.users u
    where u.id = p.user_id and u.email = '__EMAIL__' and p.col = '' and p.id = idea and not p.gone and p.data->>'k' in ('idea', 'ask') and p.data->>'st' in ('sent', 'work');
  get diagnostics n = row_count; return n;
end $$;
revoke all on function public.phone_ideas(text), public.phone_idea(text, text, jsonb) from public, anon, authenticated;
grant execute on function public.phone_ideas(text), public.phone_idea(text, text, jsonb) to anon;
