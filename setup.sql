-- Incolla tutto in Supabase → SQL Editor e premi Run (una volta sola).
create table public.profili (
  id uuid primary key references auth.users on delete cascade,
  ruolo text not null default 'utente' check (ruolo in ('utente','admin'))
);
alter table public.profili enable row level security;
grant select on public.profili to authenticated;
create policy "leggo il mio profilo" on public.profili
  for select to authenticated using (id = auth.uid());

create function public.is_admin() returns boolean
  language sql stable security definer set search_path = ''
  as $$ select exists (select 1 from public.profili where id = auth.uid() and ruolo = 'admin') $$;
grant execute on function public.is_admin() to authenticated;

-- archivio privato: lo legge solo chi ha fatto l'accesso, lo scrive solo lo script
insert into storage.buckets (id, name, public) values ('carte', 'carte', false);
create policy "utenti leggono le carte" on storage.objects
  for select to authenticated using (bucket_id = 'carte');

-- ---- area personale: cartelle e carte di ogni utente ----
create table public.cartelle (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users on delete cascade,
  nome text not null check (length(trim(nome)) between 1 and 60),
  creata timestamptz not null default now(),
  unique (user_id, nome)
);
create table public.carte_salvate (
  cartella_id uuid not null references public.cartelle on delete cascade,
  carta text not null,
  codice text not null,
  nome text not null default '',
  copie int not null check (copie > 0),
  primary key (cartella_id, carta)
);
alter table public.cartelle enable row level security;
alter table public.carte_salvate enable row level security;
grant select, insert, update, delete on public.cartelle, public.carte_salvate to authenticated;

create policy "solo le mie cartelle" on public.cartelle for all to authenticated
  using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy "solo le mie carte" on public.carte_salvate for all to authenticated
  using (exists (select 1 from public.cartelle c where c.id = cartella_id and c.user_id = auth.uid()))
  with check (exists (select 1 from public.cartelle c where c.id = cartella_id and c.user_id = auth.uid()));

-- aggiunge una scansione a una cartella, sommando le copie già presenti
create function public.aggiungi_carte(cartella uuid, elenco jsonb) returns void
  language sql security invoker set search_path = ''
  as $$
    insert into public.carte_salvate (cartella_id, carta, codice, nome, copie)
    select cartella, x.carta, x.codice, x.nome, x.copie
    from jsonb_to_recordset(elenco) as x(carta text, codice text, nome text, copie int)
    on conflict (cartella_id, carta) do update set copie = public.carte_salvate.copie + excluded.copie
  $$;
grant execute on function public.aggiungi_carte(uuid, jsonb) to authenticated;

revoke execute on function public.is_admin() from public, anon;
revoke execute on function public.aggiungi_carte(uuid, jsonb) from public, anon;
