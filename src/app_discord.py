"""
O app se atualiza sozinho quando o bot do Discord salva (item 26).

Ao apertar "Salvar" no Discord, o bot marca a hora (e o personagem) no
vinculo da conta (`discord_vinculos.ultima_gravacao`). O app confere essa
marca a cada poucos segundos, em segundo plano. Quando ela muda, busca so
os valores daquele personagem e redesenha o card dele:

- nao recarrega a conta inteira: edicoes ainda nao salvas de outros
  personagens (ou de outros campos) continuam como estao
- os valores novos tambem vao para os "originais": o proximo Salvar do
  app nao os trata como alteracao sua
"""

import supabase_db as db
from config_app import ABA_GERAL
from dados_app import _coluna_no_df
from registro import falha

INTERVALO_MS = 10_000


class DiscordMixin:
    def _iniciar_aviso_discord(self):
        """Comeca a conferir as gravacoes do bot (uma vez por sessao)."""
        if getattr(self, "_aviso_discord_ligado", False) or not self.usar_supabase:
            return
        self._aviso_discord_ligado = True
        self._marca_discord = None            # a 1a leitura so guarda a marca
        self.after(INTERVALO_MS, self._conferir_discord)

    def _conferir_discord(self):
        if not self.winfo_exists():
            return
        if (getattr(self, "offline", False) or getattr(self, "_salvando", False)
                or getattr(self, "_conferindo_discord", False)):
            self.after(INTERVALO_MS, self._conferir_discord)
            return
        self._conferindo_discord = True
        self._em_segundo_plano(
            lambda: db.aviso_discord(self.supabase, self.user_id),
            self._marca_discord_lida)

    def _marca_discord_lida(self, ok, marca):
        self._conferindo_discord = False
        if ok and marca is None:
            return                            # banco sem a coluna: para aqui
        if ok:
            anterior, self._marca_discord = self._marca_discord, marca
            if anterior is not None and marca and marca != anterior:
                nome = marca.split("|", 1)[1]
                if nome:
                    self._buscar_do_discord(nome)
        self.after(INTERVALO_MS, self._conferir_discord)

    def _buscar_do_discord(self, nome):
        self._em_segundo_plano(
            lambda: db.status_do_personagem(self.supabase, self.user_id, nome),
            lambda ok, valores: self._aplicar_do_discord(nome, valores) if ok else None)

    def _aplicar_do_discord(self, nome, valores):
        """Poe os valores do banco no personagem e redesenha o card."""
        if not valores:
            return False
        try:
            df = self.dfs.get(ABA_GERAL)
            if df is None or df.empty:
                return False
            col_nome = _coluna_no_df(df, "character_name") or "Nome"
            for tabela in (df, self.originals.get(ABA_GERAL)):
                if tabela is None or tabela.empty or col_nome not in tabela.columns:
                    continue
                linha = tabela[col_nome].astype(str) == str(nome)
                for chave in db.COLUNAS_DO_BOT:
                    coluna = _coluna_no_df(tabela, chave)
                    if coluna is None or valores.get(chave) is None:
                        continue
                    if tabela[coluna].dtype != object and isinstance(valores[chave], float):
                        tabela[coluna] = tabela[coluna].astype(float)
                    tabela.loc[linha, coluna] = valores[chave]
            self._atualizar_card(nome)
            self._guardar_copia(pendente=bool(self.modified))
            self.status(f"Discord: {nome} atualizado com o print.")
            return True
        except Exception as erro:
            falha("[Discord] aplicar a gravacao do bot", erro)
            return False
