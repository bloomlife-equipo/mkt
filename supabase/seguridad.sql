-- ============================================================
-- Bloom Life · Equipo — cerrar la base para que solo entre el equipo
-- Se pega entero en Supabase → SQL Editor → New query → Run.
-- Se puede correr más de una vez sin romper nada.
--
-- Quién puede entrar: los mails cargados en la página, en
-- Ajustes → Mails del equipo (el principal y los "otros mails").
-- Para sumar o sacar a alguien se edita esa lista, no hace falta volver acá.
-- ============================================================

-- 1) Lista de mails del equipo, leída de Ajustes
create or replace function public.mails_equipo()
returns setof text
language sql stable security definer
set search_path = public
as $$
  select lower(trim(m.mail))
  from public.registros r
  cross join lateral jsonb_array_elements(coalesce(r.data->'lista', '[]'::jsonb)) as p(persona)
  cross join lateral (
    select p.persona->>'mail'
    union all
    select jsonb_array_elements_text(coalesce(p.persona->'otros', '[]'::jsonb))
  ) as m(mail)
  where r.coleccion = 'config' and r.id = 'equipo'
    and coalesce(trim(m.mail), '') <> ''
$$;

-- 2) ¿La persona que entró es del equipo?
create or replace function public.es_del_equipo()
returns boolean
language sql stable security definer
set search_path = public
as $$
  select lower(coalesce(auth.jwt()->>'email', '')) in (select public.mails_equipo())
$$;

revoke all on function public.mails_equipo() from public, anon, authenticated;
revoke all on function public.es_del_equipo() from public;
-- anon también la puede llamar (devuelve false): así la página sabe que tiene que pedir el login
grant execute on function public.es_del_equipo() to anon, authenticated;

-- 3) Tabla de datos: se borran los permisos viejos (que dejaban entrar a cualquiera)
do $$
declare p record;
begin
  for p in select policyname from pg_policies where schemaname = 'public' and tablename = 'registros' loop
    execute format('drop policy %I on public.registros', p.policyname);
  end loop;
end $$;

alter table public.registros enable row level security;
revoke all on public.registros from anon;

create policy "equipo puede leer" on public.registros
  for select to authenticated using (public.es_del_equipo());
create policy "equipo puede crear" on public.registros
  for insert to authenticated with check (public.es_del_equipo());
create policy "equipo puede editar" on public.registros
  for update to authenticated using (public.es_del_equipo()) with check (public.es_del_equipo());
create policy "equipo puede borrar" on public.registros
  for delete to authenticated using (public.es_del_equipo());

-- 4) Archivos: la carpeta deja de ser pública
update storage.buckets set public = false where id = 'archivos';

do $$
declare p record;
begin
  for p in select policyname from pg_policies
           where schemaname = 'storage' and tablename = 'objects'
             and (coalesce(qual, '') ilike '%archivos%' or coalesce(with_check, '') ilike '%archivos%') loop
    execute format('drop policy %I on storage.objects', p.policyname);
  end loop;
end $$;

create policy "equipo lee archivos" on storage.objects
  for select to authenticated using (bucket_id = 'archivos' and public.es_del_equipo());
create policy "equipo sube archivos" on storage.objects
  for insert to authenticated with check (bucket_id = 'archivos' and public.es_del_equipo());
create policy "equipo cambia archivos" on storage.objects
  for update to authenticated using (bucket_id = 'archivos' and public.es_del_equipo());
create policy "equipo borra archivos" on storage.objects
  for delete to authenticated using (bucket_id = 'archivos' and public.es_del_equipo());

-- 5) Nadie de afuera puede crearse una cuenta: solo los mails de la lista
create or replace function public.solo_equipo()
returns trigger
language plpgsql security definer
set search_path = public
as $$
begin
  if lower(coalesce(new.email, '')) not in (select public.mails_equipo()) then
    raise exception 'Este mail no tiene acceso al espacio del equipo';
  end if;
  return new;
end $$;

drop trigger if exists solo_equipo on auth.users;
create trigger solo_equipo before insert on auth.users
  for each row execute function public.solo_equipo();
