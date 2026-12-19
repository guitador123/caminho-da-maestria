-- ===========================================================================
-- Item 34 (19/12): separacao por guilda
--
--   - cada conta pertence a UMA guilda (user_profiles.guilda_id) ou a nenhuma;
--   - a aba Guilda, a conta de outra pessoa e o Ranking so mostram as contas
--     da SUA guilda. Sem guilda, a pessoa ve so a propria conta;
--   - a pessoa entra na guilda com o CODIGO DE CONVITE (Minha conta > Guilda).
--     O nome da guilda nao e texto livre: senao bastaria escrever o nome de
--     outra guilda para ver as contas dela;
--   - o ranking do Discord (ranking_dados) e so da guilda marcada em
--     guildas.ranking_discord.
--
-- Os codigos ficam em public.guildas (RLS ligado, sem politicas: o app nao
-- le a tabela). Para ver ou trocar: Table Editor > guildas.
-- Para criar outra guilda:  insert into public.guildas (nome) values ('...');
--
-- Rode DEPOIS de guilda.sql, ranking.sql e discord.sql (pode rodar de novo).
-- ===========================================================================

-- 1) as guildas ---------------------------------------------------------------
create table if not exists public.guildas (
  id uuid default gen_random_uuid() primary key,
  nome text not null,
  -- 12 letras/numeros ao acaso: nao da para adivinhar
  codigo text not null unique
    default upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 12)),
  ranking_discord boolean not null default false,
  criada_em timestamp with time zone not null default now()
);
create unique index if not exists guildas_nome_unico
  on public.guildas (lower(trim(nome)));
create unique index if not exists guildas_um_ranking_discord
  on public.guildas (ranking_discord) where ranking_discord;
alter table public.guildas enable row level security;
revoke all on public.guildas from anon, authenticated;

alter table public.user_profiles
  add column if not exists guilda_id uuid
  references public.guildas(id) on delete set null;
create index if not exists user_profiles_guilda on public.user_profiles (guilda_id);

-- 2) ninguem muda a propria guilda direto na tabela (so com o codigo) ---------
create or replace function public.proteger_guilda_do_perfil()
returns trigger
language plpgsql
set search_path = public, pg_temp
as $$
begin
  -- dentro de entrar_na_guilda (security definer) o current_user e o dono
  if current_user in ('anon', 'authenticated') then
    if tg_op = 'INSERT' then
      if new.guilda_id is not null then
        raise exception 'a guilda so muda com o codigo de convite'
          using errcode = '42501';
      end if;
    elsif new.guilda_id is distinct from old.guilda_id then
      raise exception 'a guilda so muda com o codigo de convite'
        using errcode = '42501';
    end if;
  end if;
  return new;
end;
$$;
drop trigger if exists proteger_guilda on public.user_profiles;
create trigger proteger_guilda
  before insert or update on public.user_profiles
  for each row execute function public.proteger_guilda_do_perfil();

-- 3) quem cada um pode ver (uso interno: o app nao chama) ---------------------
create or replace function public.contas_visiveis(p_user uuid, p_guilda uuid)
returns setof uuid
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select p_user where p_user is not null
  union
  select p.id from public.user_profiles p
   where p_guilda is not null and p.guilda_id = p_guilda;
$$;

create or replace function public.contas_da_minha_guilda()
returns setof uuid
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select public.contas_visiveis(
    auth.uid(),
    (select p.guilda_id from public.user_profiles p where p.id = auth.uid()));
$$;

-- 4) a guilda no perfil -------------------------------------------------------
create or replace function public.minha_guilda()
returns text
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
begin
  if auth.uid() is null then
    raise exception 'minha_guilda: e preciso estar logado'
      using errcode = '42501';
  end if;
  return (select g.nome from public.user_profiles p
            join public.guildas g on g.id = p.guilda_id
           where p.id = auth.uid());
end;
$$;

-- devolve o nome da guilda, ou null se o codigo nao existe
create or replace function public.entrar_na_guilda(p_codigo text)
returns text
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  alvo public.guildas;
begin
  if auth.uid() is null then
    raise exception 'entrar_na_guilda: e preciso estar logado'
      using errcode = '42501';
  end if;
  select * into alvo from public.guildas g
   where g.codigo = upper(regexp_replace(coalesce(p_codigo, ''), '[^A-Za-z0-9]', '', 'g'));
  if not found then
    return null;
  end if;
  update public.user_profiles set guilda_id = alvo.id where id = auth.uid();
  if not found then
    raise exception 'entrar_na_guilda: a conta ainda nao tem perfil';
  end if;
  return alvo.nome;
end;
$$;

-- 5) a aba Guilda -------------------------------------------------------------
create or replace function public.perfis_da_guilda()
returns table (
  user_id uuid,
  nick text,
  avatar text,
  nivel_chaser bigint,
  colecao_cartas bigint,
  ataque_medio numeric,
  personagens integer
)
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
#variable_conflict use_column
begin
  if auth.uid() is null then
    raise exception 'perfis_da_guilda: e preciso estar logado'
      using errcode = '42501';
  end if;
  return query
    select uc.user_id,
           nullif(trim(max(p.nick)), ''),
           -- so o nome do personagem da foto (o formato antigo, base64,
           -- e grande demais e fica de fora)
           case when length(coalesce(max(p.avatar), '')) between 1 and 40
                then max(p.avatar) end,
           coalesce(max(uc.nivel_chaser), 0)::bigint,
           coalesce(max(uc.colecao_cartas), 0)::bigint,
           coalesce(round(avg(uc.poder)), 0)::numeric,
           count(*)::integer
      from public.user_characters uc
      left join public.user_profiles p on p.id = uc.user_id
     where uc.user_id in (select public.contas_da_minha_guilda())
     group by uc.user_id
     order by 4 desc, 6 desc;
end;
$$;

create or replace function public.conta_da_guilda(p_user uuid)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
begin
  if auth.uid() is null then
    raise exception 'conta_da_guilda: e preciso estar logado'
      using errcode = '42501';
  end if;
  if p_user is null
     or p_user not in (select public.contas_da_minha_guilda()) then
    raise exception 'conta_da_guilda: essa conta nao e da sua guilda'
      using errcode = '42501';
  end if;
  return jsonb_build_object(
    'perfil', (
      select jsonb_build_object(
               'nick', nullif(trim(p.nick), ''),
               'avatar', case when length(coalesce(p.avatar, '')) between 1 and 40
                              then p.avatar end)
        from public.user_profiles p where p.id = p_user),
    'personagens', coalesce((
      select jsonb_agg(to_jsonb(uc) - 'user_id' - 'updated_at')
        from public.user_characters uc where uc.user_id = p_user), '[]'::jsonb),
    'pecas_void', coalesce((
      select jsonb_agg(to_jsonb(t) - 'updated_at')
        from public.user_pecas_void t
        join public.user_characters uc on uc.id = t.character_id
       where uc.user_id = p_user), '[]'::jsonb),
    'acessorios_titulo', coalesce((
      select jsonb_agg(to_jsonb(t) - 'updated_at')
        from public.user_acessorios_titulo t
        join public.user_characters uc on uc.id = t.character_id
       where uc.user_id = p_user), '[]'::jsonb),
    'semanais', coalesce((
      select jsonb_agg(to_jsonb(t) - 'updated_at')
        from public.user_semanais t
        join public.user_characters uc on uc.id = t.character_id
       where uc.user_id = p_user), '[]'::jsonb)
  );
end;
$$;

-- 6) o ranking ---------------------------------------------------------------
create or replace function public.ranking_de(p_user uuid, p_guilda uuid)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
begin
  return jsonb_build_object(
    'contas', coalesce((
      select jsonb_agg(c)
        from (
          select uc.user_id,
                 nullif(trim(max(p.nick)), '') as nick,
                 coalesce(max(uc.nivel_chaser), 0) as nivel_chaser,
                 coalesce(max(uc.colecao_cartas), 0) as colecao_cartas,
                 coalesce(round(avg(uc.poder)), 0) as ataque_medio,
                 case when length(coalesce(max(p.avatar), '')) between 1 and 40
                      then max(p.avatar) end as avatar,
                 coalesce(sum((
                   select count(*)
                     from public.user_semanais us,
                          jsonb_each(to_jsonb(us)) as d(chave, valor)
                    where us.character_id = uc.id
                      and d.chave in ('fornalha_infernal', 'altar_da_runha',
                                      'torre_das_ilusoes_semanal', 'void_123',
                                      'void_4', 'caminho_abissal',
                                      'terra_do_julgamento')
                      and d.valor = 'true'::jsonb)), 0) as dungeons
            from public.user_characters uc
            left join public.user_profiles p on p.id = uc.user_id
           where uc.user_id in (select public.contas_visiveis(p_user, p_guilda))
           group by uc.user_id
        ) c), '[]'::jsonb),
    'personagens', coalesce((
      select jsonb_agg(jsonb_build_object(
               'user_id', uc.user_id,
               'character_name', uc.character_name,
               'poder', coalesce(uc.poder, 0),
               'ataque', coalesce((to_jsonb(uc) ->> 'ataque')::numeric, 0),
               'ataque_especial',
                 coalesce((to_jsonb(uc) ->> 'ataque_especial')::numeric, 0),
               'critico', coalesce((to_jsonb(uc) ->> 'critico')::numeric, 0),
               'dano_critico',
                 coalesce((to_jsonb(uc) ->> 'dano_critico')::numeric, 0)))
        from public.user_characters uc
       where uc.user_id in (select public.contas_visiveis(p_user, p_guilda))), '[]'::jsonb)
  );
end;
$$;

-- a guia Ranking do app: a guilda de quem esta logado
create or replace function public.ranking_da_guilda()
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
begin
  if auth.uid() is null then
    raise exception 'ranking_da_guilda: e preciso estar logado'
      using errcode = '42501';
  end if;
  return public.ranking_de(auth.uid(),
    (select p.guilda_id from public.user_profiles p where p.id = auth.uid()));
end;
$$;

-- a Edge Function do Discord: a guilda com ranking_discord
create or replace function public.ranking_dados()
returns jsonb
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select public.ranking_de(null,
    (select g.id from public.guildas g where g.ranking_discord));
$$;

-- 7) quem chama o que ---------------------------------------------------------
revoke execute on function public.contas_visiveis(uuid, uuid) from public, anon, authenticated;
revoke execute on function public.contas_da_minha_guilda() from public, anon, authenticated;
revoke execute on function public.ranking_de(uuid, uuid) from public, anon, authenticated;
revoke execute on function public.proteger_guilda_do_perfil() from public, anon, authenticated;
revoke execute on function public.ranking_dados() from public, anon, authenticated;
grant execute on function public.ranking_dados() to service_role;
revoke execute on function public.minha_guilda() from public, anon;
revoke execute on function public.entrar_na_guilda(text) from public, anon;
revoke execute on function public.perfis_da_guilda() from public, anon;
revoke execute on function public.conta_da_guilda(uuid) from public, anon;
revoke execute on function public.ranking_da_guilda() from public, anon;
grant execute on function public.minha_guilda() to authenticated;
grant execute on function public.entrar_na_guilda(text) to authenticated;
grant execute on function public.perfis_da_guilda() to authenticated;
grant execute on function public.conta_da_guilda(uuid) to authenticated;
grant execute on function public.ranking_da_guilda() to authenticated;

notify pgrst, 'reload schema';
