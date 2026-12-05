-- ===========================================================================
-- Item 23 (05/12): as 5 propriedades de cada peca do Void
--
-- Uma coluna de texto por peca (os 7 equipamentos e os 5 acessorios) em
-- user_pecas_void, com os 5 slots separados por "|" (a posicao conta; slot
-- vazio fica vazio) e cada slot "chave:valor" (valor com ponto):
--   prop_arma = 'ataque:470|dano_critico:29.4|critico:2.1||costas:3.5'
-- A lista das 15 propriedades, os intervalos e a raridade ficam no app
-- (src/dados_app.py, PROPRIEDADES_VOID).
--
-- Rode no SQL Editor do Supabase (pode rodar de novo sem problema).
-- Sem as colunas o app continua funcionando, mas as propriedades nao sao
-- gravadas.
-- ===========================================================================

alter table public.user_pecas_void
  add column if not exists prop_arma    text default '',
  add column if not exists prop_luvas   text default '',
  add column if not exists prop_cota    text default '',
  add column if not exists prop_botas   text default '',
  add column if not exists prop_capa    text default '',
  add column if not exists prop_calca   text default '',
  add column if not exists prop_elmo    text default '',
  add column if not exists prop_escudos text default '',
  add column if not exists prop_asas    text default '',
  add column if not exists prop_facas   text default '',
  add column if not exists prop_mascara text default '',
  add column if not exists prop_diadema text default '';

-- PostgREST: recarrega as colunas para o app enxergar as novas
notify pgrst, 'reload schema';

-- conferencia: deve listar as 12 colunas
select column_name, data_type
  from information_schema.columns
 where table_schema = 'public' and table_name = 'user_pecas_void'
   and column_name like 'prop_%'
 order by column_name;
