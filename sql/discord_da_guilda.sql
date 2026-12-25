-- ===========================================================================
-- Caminho da Maestria - o bot do Discord e so da guilda do Discord
--
-- O ranking do Discord ja era so da guilda marcada em guildas.ranking_discord
-- (sql/separacao_guilda.sql). Agora o /vincular e o /status tambem:
--   - so quem e dessa guilda consegue gerar o codigo do /vincular
--   - quem sai dela (ou troca de guilda) perde o vinculo na hora. Os dados dos
--     personagens nao mudam; se voltar, e so vincular de novo
--   - o app pergunta discord_liberado() para mostrar ou esconder a secao
--
-- Rode DEPOIS de discord_bot.sql e separacao_guilda.sql (e de novo, se rodar o
-- discord_bot.sql outra vez: ele recria a funcao sem a trava).
-- ===========================================================================

-- 1) a guilda desta conta tem o bot do Discord? (uso interno) ----------------
create or replace function public.guilda_tem_discord(p_guilda uuid)
returns boolean
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select coalesce((select g.ranking_discord from public.guildas g
                    where g.id = p_guilda), false);
$$;
revoke all on function public.guilda_tem_discord(uuid)
  from public, anon, authenticated;

-- 2) a mesma pergunta, para a conta logada (o app chama) ---------------------
create or replace function public.discord_liberado()
returns boolean
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select public.guilda_tem_discord(
    (select p.guilda_id from public.user_profiles p where p.id = auth.uid()));
$$;
revoke all on function public.discord_liberado() from public, anon;
grant execute on function public.discord_liberado() to authenticated;

-- 3) o codigo do /vincular, agora com a trava --------------------------------
create or replace function public.gerar_codigo_discord()
returns text
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  novo text;
begin
  if auth.uid() is null then
    raise exception 'precisa estar logado';
  end if;
  if not public.discord_liberado() then
    raise exception 'o bot do Discord e exclusivo da guilda dele'
      using errcode = '42501';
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

-- 4) saiu da guilda: o vinculo, o codigo e a leitura pendente vao junto ------
create or replace function public.desvincular_discord_ao_sair()
returns trigger
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  if new.guilda_id is distinct from old.guilda_id
     and not public.guilda_tem_discord(new.guilda_id) then
    delete from public.discord_codigos where user_id = new.id;
    delete from public.discord_leituras where user_id = new.id;
    delete from public.discord_vinculos where user_id = new.id;
  end if;
  return null;
end;
$$;
revoke all on function public.desvincular_discord_ao_sair()
  from public, anon, authenticated;
drop trigger if exists desvincular_discord on public.user_profiles;
create trigger desvincular_discord
  after update of guilda_id on public.user_profiles
  for each row execute function public.desvincular_discord_ao_sair();

-- Conferencia: anon nao pode nada; logado so as duas do app -------------------
select f as funcao,
       has_function_privilege('anon', 'public.' || f, 'execute') as anon_pode,
       has_function_privilege('authenticated', 'public.' || f, 'execute') as logado_pode
  from unnest(array['guilda_tem_discord(uuid)', 'discord_liberado()',
                    'gerar_codigo_discord()', 'desvincular_discord_ao_sair()']) f;
