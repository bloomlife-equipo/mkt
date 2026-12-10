-- Aviso por mail al asignar un responsable a una tarea de los tableros.
create extension if not exists pg_net with schema extensions;

-- Registro de avisos enviados (uno por tarea y responsable). Solo lo usa la Edge Function.
create table if not exists public.avisos (
  coleccion text not null,
  id text not null,
  responsable text not null,
  enviado timestamptz not null default now(),
  primary key (coleccion, id, responsable)
);
alter table public.avisos enable row level security;

create or replace function public.avisar_tarea() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if new.coleccion in ('redes','disenos','ads','mkt')
     and coalesce(new.data->>'responsable','') <> ''
     and (tg_op = 'INSERT' or coalesce(old.data->>'responsable','') is distinct from new.data->>'responsable') then
    perform net.http_post(
      url := 'https://ttzdyjkmyznemzowqzkj.supabase.co/functions/v1/avisar-tarea',
      body := jsonb_build_object('coleccion', new.coleccion, 'id', new.id),
      headers := '{"Content-Type":"application/json"}'::jsonb
    );
  end if;
  return new;
end $$;

drop trigger if exists avisar_tarea on public.registros;
create trigger avisar_tarea after insert or update on public.registros
  for each row execute function public.avisar_tarea();
