-- ===========================================================================
-- Arvore do Despertar e da Libertacao: os 22 nucleos de cada personagem
--
-- Uma coluna de texto em user_characters com 22 campos separados por "|", na
-- ordem do jogo (vazio = bloqueado, '1' = principal desbloqueado, '+' = apoio
-- sem dados, 'status:valor:cor' = apoio anotado). Vazio = sem anotacao.
--
-- A Guilda (conta_da_guilda) ja devolve a linha inteira de user_characters,
-- entao a arvore aparece nos cards das outras contas sem mudar nenhuma funcao.
--
-- Rode no SQL Editor do Supabase (pode rodar de novo sem problema).
-- Sem a coluna o app continua funcionando, mas a arvore nao e gravada.
-- ===========================================================================

alter table public.user_characters
  add column if not exists arvore_despertar text default '';

-- PostgREST: recarrega as colunas para o app enxergar a nova
notify pgrst, 'reload schema';

-- conferencia: deve listar 1 linha (arvore_despertar | text)
select column_name, data_type
  from information_schema.columns
 where table_schema = 'public' and table_name = 'user_characters'
   and column_name = 'arvore_despertar';
