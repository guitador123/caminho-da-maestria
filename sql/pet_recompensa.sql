-- ===========================================================================
-- Item 20 (01/12): o pet do Sistema de Recompensa de cada personagem
--
-- Uma coluna de texto em user_characters com a TEMPORADA (1 a 11) e o NOME
-- do pet, separados por "|":
--   pet_recompensa = '11|Bolinha'      (vazio = o personagem nao tem pet)
--
-- A Guilda (conta_da_guilda) ja devolve a linha inteira de user_characters,
-- entao o pet aparece nos cards das outras contas sem mudar nenhuma funcao.
--
-- Rode no SQL Editor do Supabase (pode rodar de novo sem problema).
-- Sem a coluna o app continua funcionando, mas o pet nao e gravado.
-- ===========================================================================

alter table public.user_characters
  add column if not exists pet_recompensa text default '';

-- PostgREST: recarrega as colunas para o app enxergar a nova
notify pgrst, 'reload schema';

-- conferencia: deve listar 1 linha (pet_recompensa | text)
select column_name, data_type
  from information_schema.columns
 where table_schema = 'public' and table_name = 'user_characters'
   and column_name = 'pet_recompensa';
