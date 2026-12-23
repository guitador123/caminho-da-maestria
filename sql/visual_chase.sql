-- ===========================================================================
-- Item 39 (22/12): Visual Chase (a colecao de visuais da conta)
--
-- Um valor POR CONTA: {"nivel": 142, "status": {"ataque": 700, ...}}
-- (as chaves e os maximos estao em src/visual_chase.py). O dono so le e
-- grava a propria linha (as politicas de user_profiles ja cuidam disso).
--
-- Rode no SQL Editor do Supabase (pode rodar de novo sem problema).
-- Sem a coluna o app continua funcionando, mas nao grava o Visual Chase.
-- ===========================================================================
alter table public.user_profiles
  add column if not exists visual_chase jsonb;

alter table public.user_profiles
  drop constraint if exists user_profiles_visual_chase_check;
alter table public.user_profiles
  add constraint user_profiles_visual_chase_check
  check (visual_chase is null
         or (jsonb_typeof(visual_chase) = 'object'
             and octet_length(visual_chase::text) <= 2000));

notify pgrst, 'reload schema';
