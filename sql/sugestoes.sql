-- ===========================================================================
-- Item 35 (21/12): a guia "Sugestao"
--
--   - o player manda uma sugestao ou um bug (ate 3 prints) e acompanha o
--     status e a resposta em "Minhas sugestoes";
--   - a conta administradora (tabela admins) ve a caixa de entrada, responde
--     e apaga. As funcoes dela nunca devolvem quem mandou;
--   - status "resolvida" ou "recusada" apaga os prints (gatilho);
--   - limites: 3 envios por conta em 24 h, 3 prints por relato (so JPEG),
--     600 KB por print e 150 MB somando todos (lotado, o relato entra sem os prints).
--
-- Seguranca (igual a sql/ranking.sql): as tabelas ficam fechadas (RLS ligado,
-- sem politicas); o app so usa as funcoes, que precisam de login (anon nao
-- chama). Ninguem vira admin pelo app: ver o fim do arquivo.
--
-- Rode no SQL Editor do Supabase (pode rodar de novo sem problema).
-- ===========================================================================

-- 1) as tabelas ---------------------------------------------------------------
create table if not exists public.admins (
  user_id uuid primary key references auth.users(id) on delete cascade
);

create table if not exists public.sugestoes (
  id uuid default gen_random_uuid() primary key,
  codigo text not null unique
    check (codigo ~ '^[ABCDEFGHJKMNPQRSTUVWXYZ23456789]{4}$'),
  tipo text not null check (tipo in ('sugestao', 'bug')),
  texto text not null check (char_length(texto) between 1 and 1000),
  dados jsonb,
  autor uuid not null references auth.users(id) on delete cascade,
  status text not null default 'recebida'
    check (status in ('recebida', 'em_analise', 'resolvida', 'recusada')),
  resposta text check (char_length(resposta) <= 500),
  novidade_para_o_autor boolean not null default false,
  criada_em timestamp with time zone not null default now(),
  atualizada_em timestamp with time zone not null default now()
);
create index if not exists sugestoes_autor
  on public.sugestoes (autor, criada_em desc);
create index if not exists sugestoes_recentes
  on public.sugestoes (criada_em desc);

create table if not exists public.sugestoes_prints (
  sugestao_id uuid not null
    references public.sugestoes(id) on delete cascade,
  ordem integer not null check (ordem between 1 and 3),
  imagem bytea not null check (octet_length(imagem) between 1 and 614400),
  unique (sugestao_id, ordem)
);

alter table public.admins enable row level security;
alter table public.sugestoes enable row level security;
alter table public.sugestoes_prints enable row level security;
revoke all on public.admins from anon, authenticated;
revoke all on public.sugestoes from anon, authenticated;
revoke all on public.sugestoes_prints from anon, authenticated;

-- 2) resolvida ou recusada: os prints sao apagados ----------------------------
create or replace function public.apagar_prints_encerrados()
returns trigger
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  delete from public.sugestoes_prints p where p.sugestao_id = new.id;
  return null;
end;
$$;
drop trigger if exists apagar_prints_encerrados on public.sugestoes;
create trigger apagar_prints_encerrados
  after update of status on public.sugestoes
  for each row
  when (new.status in ('resolvida', 'recusada')
        and new.status is distinct from old.status)
  execute function public.apagar_prints_encerrados();

-- 3) quem e admin (uso interno: o app chama sou_admin) ------------------------
create or replace function public.eh_admin()
returns boolean
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select exists (select 1 from public.admins a where a.user_id = auth.uid());
$$;

create or replace function public.sou_admin()
returns boolean
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
begin
  if auth.uid() is null then
    raise exception 'sou_admin: e preciso estar logado'
      using errcode = '42501';
  end if;
  return public.eh_admin();
end;
$$;

-- 4) o player -----------------------------------------------------------------
-- os prints chegam em base64; a mensagem de erro comeca com o nome que o app
-- reconhece (limite_diario, tipo_invalido, texto_invalido, prints_demais,
-- print_grande, print_invalido)
create or replace function public.enviar_sugestao(
  p_tipo text,
  p_texto text,
  p_dados jsonb,
  p_prints text[]
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_texto text := regexp_replace(coalesce(p_texto, ''), '^\s+|\s+$', '', 'g');
  v_dados jsonb;
  v_base64 text;
  v_imagem bytea;
  v_imagens bytea[] := '{}';
  v_tamanho bigint := 0;
  v_sem_espaco boolean := false;
  v_letras constant text := 'ABCDEFGHJKMNPQRSTUVWXYZ23456789';
  v_codigo text;
  v_id uuid;
begin
  if auth.uid() is null then
    raise exception 'enviar_sugestao: e preciso estar logado'
      using errcode = '42501';
  end if;
  if p_tipo is null or p_tipo not in ('sugestao', 'bug') then
    raise exception 'tipo_invalido: use sugestao ou bug';
  end if;
  if char_length(v_texto) not between 1 and 1000 then
    raise exception 'texto_invalido: o texto tem de 1 a 1000 caracteres';
  end if;
  if coalesce(cardinality(p_prints), 0) > 3 then
    raise exception 'prints_demais: ate 3 prints por relato';
  end if;

  -- um envio por vez: chamadas em paralelo nao furam os limites abaixo
  perform pg_advisory_xact_lock(hashtext('public.enviar_sugestao'));

  if (select count(*) from public.sugestoes s
       where s.autor = auth.uid()
         and s.criada_em > now() - interval '24 hours') >= 3 then
    raise exception 'limite_diario: ate 3 envios em 24 horas';
  end if;

  foreach v_base64 in array coalesce(p_prints, '{}'::text[]) loop
    v_imagem := decode(v_base64, 'base64');
    -- so JPEG (comeco FF D8 FF): a caixa do admin vai decodificar isto
    if substring(v_imagem from 1 for 3) is distinct from '\xffd8ff'::bytea then
      raise exception 'print_invalido: cada print precisa ser um JPEG';
    end if;
    if octet_length(v_imagem) > 614400 then
      raise exception 'print_grande: cada print pode ter ate 600 KB';
    end if;
    v_imagens := v_imagens || v_imagem;
    v_tamanho := v_tamanho + octet_length(v_imagem);
  end loop;

  -- teto geral de 150 MB: lotado, o relato entra sem os prints
  if v_tamanho > 0
     and v_tamanho + (select coalesce(sum(octet_length(p.imagem)), 0)
                        from public.sugestoes_prints p) > 157286400 then
    v_sem_espaco := true;
    v_imagens := '{}';
  end if;

  -- dados tecnicos: so no bug, e so um objeto pequeno
  if p_tipo = 'bug' and jsonb_typeof(p_dados) = 'object'
     and octet_length(p_dados::text) <= 2000 then
    v_dados := p_dados;
  end if;

  -- codigo de 4 caracteres; se ja existe, sorteia outro
  loop
    select string_agg(
             substr(v_letras,
                    1 + floor(random() * length(v_letras))::integer, 1), '')
      into v_codigo
      from generate_series(1, 4);
    insert into public.sugestoes (codigo, tipo, texto, dados, autor)
    values (v_codigo, p_tipo, v_texto, v_dados, auth.uid())
    on conflict (codigo) do nothing
    returning id into v_id;
    exit when v_id is not null;
  end loop;

  insert into public.sugestoes_prints (sugestao_id, ordem, imagem)
  select v_id, u.ordem::integer, u.imagem
    from unnest(v_imagens) with ordinality as u(imagem, ordem);

  return jsonb_build_object('codigo', v_codigo,
                            'prints', cardinality(v_imagens),
                            'sem_espaco', v_sem_espaco);
end;
$$;

create or replace function public.minhas_sugestoes()
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
begin
  if auth.uid() is null then
    raise exception 'minhas_sugestoes: e preciso estar logado'
      using errcode = '42501';
  end if;
  return coalesce((
    select jsonb_agg(jsonb_build_object(
             'codigo', s.codigo,
             'tipo', s.tipo,
             'texto', s.texto,
             'status', s.status,
             'resposta', s.resposta,
             'criada_em', s.criada_em,
             'atualizada_em', s.atualizada_em,
             'prints', (select count(*) from public.sugestoes_prints p
                         where p.sugestao_id = s.id),
             'novidade', s.novidade_para_o_autor)
           order by s.criada_em desc)
      from public.sugestoes s
     where s.autor = auth.uid()), '[]'::jsonb);
end;
$$;

create or replace function public.tem_novidade_sugestao()
returns boolean
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
begin
  if auth.uid() is null then
    raise exception 'tem_novidade_sugestao: e preciso estar logado'
      using errcode = '42501';
  end if;
  return exists (select 1 from public.sugestoes s
                  where s.autor = auth.uid() and s.novidade_para_o_autor);
end;
$$;

create or replace function public.marcar_sugestoes_vistas()
returns void
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  if auth.uid() is null then
    raise exception 'marcar_sugestoes_vistas: e preciso estar logado'
      using errcode = '42501';
  end if;
  update public.sugestoes s
     set novidade_para_o_autor = false
   where s.autor = auth.uid() and s.novidade_para_o_autor;
end;
$$;

-- 5) o admin (nenhuma destas devolve o autor) ---------------------------------
create or replace function public.caixa_de_sugestoes(p_status text default null)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
begin
  if auth.uid() is null then
    raise exception 'caixa_de_sugestoes: e preciso estar logado'
      using errcode = '42501';
  end if;
  if not public.eh_admin() then
    raise exception 'so_admin' using errcode = '42501';
  end if;
  return coalesce((
    select jsonb_agg(jsonb_build_object(
             'id', s.id,
             'codigo', s.codigo,
             'tipo', s.tipo,
             'texto', s.texto,
             'dados', s.dados,
             'status', s.status,
             'resposta', s.resposta,
             'criada_em', s.criada_em,
             'prints', (select count(*) from public.sugestoes_prints p
                         where p.sugestao_id = s.id))
           order by s.criada_em desc)
      from (select * from public.sugestoes t
             where p_status is null or t.status = p_status
             order by t.criada_em desc
             limit 100) s), '[]'::jsonb);
end;
$$;

create or replace function public.prints_da_sugestao(p_id uuid)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
begin
  if auth.uid() is null then
    raise exception 'prints_da_sugestao: e preciso estar logado'
      using errcode = '42501';
  end if;
  if not public.eh_admin() then
    raise exception 'so_admin' using errcode = '42501';
  end if;
  return coalesce((
    select jsonb_agg(encode(p.imagem, 'base64') order by p.ordem)
      from public.sugestoes_prints p
     where p.sugestao_id = p_id), '[]'::jsonb);
end;
$$;

create or replace function public.responder_sugestao(
  p_id uuid,
  p_status text,
  p_resposta text
)
returns void
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_resposta text :=
    nullif(regexp_replace(coalesce(p_resposta, ''), '^\s+|\s+$', '', 'g'), '');
begin
  if auth.uid() is null then
    raise exception 'responder_sugestao: e preciso estar logado'
      using errcode = '42501';
  end if;
  if not public.eh_admin() then
    raise exception 'so_admin' using errcode = '42501';
  end if;
  if p_status is null or p_status not in
     ('recebida', 'em_analise', 'resolvida', 'recusada') then
    raise exception 'status_invalido';
  end if;
  if char_length(v_resposta) > 500 then
    raise exception 'resposta_invalida: ate 500 caracteres';
  end if;
  update public.sugestoes s
     set status = p_status,
         resposta = v_resposta,
         -- aqui s.status e s.resposta ainda sao os valores antigos: salvar
         -- sem mudar nada nao acende o pontinho do autor
         novidade_para_o_autor = s.novidade_para_o_autor
           or s.status is distinct from p_status
           or s.resposta is distinct from v_resposta,
         atualizada_em = case
           when s.status is distinct from p_status
             or s.resposta is distinct from v_resposta then now()
           else s.atualizada_em
         end
   where s.id = p_id;
end;
$$;

create or replace function public.apagar_sugestao(p_id uuid)
returns void
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  if auth.uid() is null then
    raise exception 'apagar_sugestao: e preciso estar logado'
      using errcode = '42501';
  end if;
  if not public.eh_admin() then
    raise exception 'so_admin' using errcode = '42501';
  end if;
  -- os prints vao junto (on delete cascade)
  delete from public.sugestoes s where s.id = p_id;
end;
$$;

-- 6) quem chama o que ---------------------------------------------------------
revoke execute on function public.apagar_prints_encerrados() from public, anon, authenticated;
revoke execute on function public.eh_admin() from public, anon, authenticated;
revoke execute on function public.sou_admin() from public, anon;
revoke execute on function public.enviar_sugestao(text, text, jsonb, text[]) from public, anon;
revoke execute on function public.minhas_sugestoes() from public, anon;
revoke execute on function public.tem_novidade_sugestao() from public, anon;
revoke execute on function public.marcar_sugestoes_vistas() from public, anon;
revoke execute on function public.caixa_de_sugestoes(text) from public, anon;
revoke execute on function public.prints_da_sugestao(uuid) from public, anon;
revoke execute on function public.responder_sugestao(uuid, text, text) from public, anon;
revoke execute on function public.apagar_sugestao(uuid) from public, anon;
grant execute on function public.sou_admin() to authenticated;
grant execute on function public.enviar_sugestao(text, text, jsonb, text[]) to authenticated;
grant execute on function public.minhas_sugestoes() to authenticated;
grant execute on function public.tem_novidade_sugestao() to authenticated;
grant execute on function public.marcar_sugestoes_vistas() to authenticated;
grant execute on function public.caixa_de_sugestoes(text) to authenticated;
grant execute on function public.prints_da_sugestao(uuid) to authenticated;
grant execute on function public.responder_sugestao(uuid, text, text) to authenticated;
grant execute on function public.apagar_sugestao(uuid) to authenticated;

-- PostgREST: recarrega as funcoes para o app enxergar
notify pgrst, 'reload schema';

-- 7) marcar a conta admin (rodar UMA vez, a mao, no SQL Editor; troque o
-- e-mail so la, nunca neste arquivo):
--
--   insert into public.admins (user_id)
--   select id from auth.users where email = '<seu e-mail>'
--   on conflict do nothing;
