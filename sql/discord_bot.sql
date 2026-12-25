-- =============================================================================
-- Caminho da Maestria - bot do Discord (item 26)
--
-- O bot le o print do status do jogo e grava no personagem. Para saber DE QUEM
-- e o Discord, a pessoa gera um codigo no app (Minha conta > Discord) e manda
-- /vincular <codigo> no Discord, uma vez.
--
--   discord_codigos   o codigo de 6 digitos de cada conta (vale 10 minutos)
--   discord_vinculos  qual usuario do Discord e de qual conta do app
--   discord_leituras  o que o bot leu do print, esperando o "Salvar"
--
-- Seguranca:
--   - as 3 tabelas tem RLS ligado. Do app, cada um so VE e APAGA o proprio
--     vinculo; codigos e leituras nao sao lidos nem gravados pelo app
--   - o codigo so sai pela funcao gerar_codigo_discord() (precisa de login)
--   - quem grava no personagem e a Edge Function bot-discord, com a chave de
--     servico (que fica so nos segredos do Supabase), e so na conta vinculada
--
-- Rode inteiro no SQL Editor. Pode rodar de novo, mas rode em seguida o
-- discord_da_guilda.sql: e ele que limita o bot a guilda do Discord.
-- =============================================================================

create table if not exists public.discord_codigos (
  user_id uuid primary key references auth.users (id) on delete cascade,
  codigo text not null unique,
  expira_em timestamptz not null
);
alter table public.discord_codigos enable row level security;

create table if not exists public.discord_vinculos (
  discord_id text primary key,
  user_id uuid not null unique references auth.users (id) on delete cascade,
  discord_nome text,
  criado_em timestamptz not null default now()
);
alter table public.discord_vinculos enable row level security;
-- (1.8.6) quando o bot salvou por ultimo: o app confere isto a cada 10 s e
-- atualiza o card do personagem sozinho
alter table public.discord_vinculos
  add column if not exists ultima_gravacao timestamptz,
  add column if not exists ultimo_personagem text;

drop policy if exists "ver o proprio vinculo" on public.discord_vinculos;
create policy "ver o proprio vinculo" on public.discord_vinculos
  for select to authenticated using (user_id = auth.uid());
drop policy if exists "desvincular o proprio" on public.discord_vinculos;
create policy "desvincular o proprio" on public.discord_vinculos
  for delete to authenticated using (user_id = auth.uid());

create table if not exists public.discord_leituras (
  id uuid primary key default gen_random_uuid(),
  discord_id text not null,
  user_id uuid not null references auth.users (id) on delete cascade,
  personagem text not null,
  valores jsonb not null,
  criado_em timestamptz not null default now()
);
alter table public.discord_leituras enable row level security;
-- (sem policies: so a chave de servico da Edge Function le e grava)

revoke all on public.discord_codigos from anon, authenticated;
revoke all on public.discord_leituras from anon, authenticated;
revoke all on public.discord_vinculos from anon;
grant select, delete on public.discord_vinculos to authenticated;

-- ---------------------------------------------------------------------------
-- O codigo de 6 digitos da conta logada (troca o anterior). Vale 10 minutos.
create or replace function public.gerar_codigo_discord()
returns text
language plpgsql
security definer
set search_path = public
as $$
declare
  novo text;
begin
  if auth.uid() is null then
    raise exception 'precisa estar logado';
  end if;
  delete from discord_codigos where expira_em < now();
  loop
    novo := lpad((floor(random() * 1000000))::int::text, 6, '0');
    exit when not exists (select 1 from discord_codigos where codigo = novo);
  end loop;
  insert into discord_codigos (user_id, codigo, expira_em)
    values (auth.uid(), novo, now() + interval '10 minutes')
    on conflict (user_id) do update
      set codigo = excluded.codigo, expira_em = excluded.expira_em;
  return novo;
end;
$$;

revoke all on function public.gerar_codigo_discord() from public, anon;
grant execute on function public.gerar_codigo_discord() to authenticated;

-- ---------------------------------------------------------------------------
-- Conferencia (deve mostrar rls = true nas 3 e a funcao so para authenticated)
select tablename, rowsecurity as rls
  from pg_tables
 where schemaname = 'public' and tablename like 'discord_%'
 order by tablename;

select has_function_privilege('anon', 'public.gerar_codigo_discord()', 'execute')
         as anon_pode,
       has_function_privilege('authenticated', 'public.gerar_codigo_discord()',
                              'execute') as logado_pode;
