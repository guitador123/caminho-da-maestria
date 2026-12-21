-- Contagem de leituras da lista da arvore pela IA (Gemini).
-- Pode rodar quantas vezes quiser (idempotente).
-- Só a Edge Function ler-lista-ia (service_role) acessa a tabela e a funcao.

create table if not exists public.leituras_ia (
  user_id uuid not null references auth.users(id) on delete cascade,
  dia date not null default (now() at time zone 'utc')::date,
  vezes int not null default 0,
  primary key (user_id, dia)
);

-- RLS ligado e sem policies: anon e authenticated nao leem nem gravam nada.
alter table public.leituras_ia enable row level security;

revoke all on public.leituras_ia from anon, authenticated;

-- Incrementa o contador do dia do usuario e diz se ainda esta dentro do limite.
create or replace function public.contar_leitura_ia(p_user uuid, p_limite int)
returns boolean
language plpgsql
security definer
set search_path = public
as $$
declare
  v_vezes int;
begin
  insert into public.leituras_ia (user_id, dia, vezes)
  values (p_user, (now() at time zone 'utc')::date, 1)
  on conflict (user_id, dia) do update
    set vezes = public.leituras_ia.vezes + 1
  returning vezes into v_vezes;

  return v_vezes <= p_limite;
end;
$$;

revoke execute on function public.contar_leitura_ia(uuid, int) from public, anon, authenticated;
grant execute on function public.contar_leitura_ia(uuid, int) to service_role;
