# -*- coding: utf-8 -*-
"""
As guias do topo (Maestria, Guilda, Evolucao) na tela principal.

Parte da tela principal (`GrandChaseApp` herda de `PaginasMixin`).

A Maestria e o proprio canvas principal (a barra de guias e desenhada nele
e fica fixa no topo). Guilda e Evolucao sao paginas por cima dele
(paginas.py): voltar para a Maestria so esconde a pagina, entao a rolagem
e os filtros continuam como estavam.
"""

import tkinter as tk

from paginas import (BarraAbas, PaginaConta, PaginaEvolucao, PaginaGuilda,
                     PaginaRanking)
from pagina_comparar import PaginaComparar
from pagina_arvore import PaginaArvore
from pagina_sugestao import PaginaSugestao
from registro import falha


# a coluna da arvore criada no dataframe quando ainda nao veio do banco
ROTULO_ARVORE = "Árvore do Despertar"


def _mesmo_valor(atual, novo):
    """O que ja esta na tabela e o novo valor sao o mesmo? (9, 9.0 e "9"
    sao iguais; NaN e vazio)"""
    from arvore_despertar import texto_limpo
    if isinstance(novo, int):
        try:
            return float(atual) == novo
        except (TypeError, ValueError):
            return False
    return texto_limpo(atual) == str(novo)


class PaginasMixin:

    def _iniciar_paginas(self):
        self.pagina_atual = "maestria"
        self._paginas = {}
        # guias com pontinho (o mesmo conjunto em todas as barras)
        self._novidades_guias = set()
        self._versao_novidade = 0
        self._barra_maestria = BarraAbas(self.canvas, self.ir_para,
                                         self._novidades_guias)
        # Esc volta para a Maestria
        self.bind("<Escape>", lambda e: self.ir_para("maestria"), add="+")

    # --------------------------------------------------- barra na Maestria
    def _desenhar_abas_maestria(self):
        try:
            self._barra_maestria.desenhar(self.lay, "maestria")
        except tk.TclError:
            pass                      # janela ja fechada
        except Exception as erro:
            falha("[Guias] desenhar a barra", erro)

    def _elevar_abas(self):
        """Itens novos (cards redesenhados) nascem por cima: a barra volta
        para o topo."""
        barra = getattr(self, "_barra_maestria", None)
        if barra is not None:
            barra.fixar()

    # ----------------------------------------------- pontinho de novidade
    def _novidade_sugestao(self, ligado):
        """Liga/desliga o pontinho da guia Sugestao e redesenha as barras."""
        # quem perguntou ao banco antes disto ficou com a resposta velha
        self._versao_novidade += 1
        if ligado == ("sugestao" in self._novidades_guias):
            return
        if ligado:
            self._novidades_guias.add("sugestao")
        else:
            self._novidades_guias.discard("sugestao")
        self._barra_maestria.atualizar()
        for pagina in self._paginas.values():
            pagina.barra.atualizar()

    # ------------------------------------------------------------ trocar
    def _pagina(self, chave):
        pagina = self._paginas.get(chave)
        if pagina is None:
            classe = {"guilda": PaginaGuilda, "evolucao": PaginaEvolucao,
                      "conta": PaginaConta, "ranking": PaginaRanking,
                      "comparar": PaginaComparar,
                      "arvore": PaginaArvore,
                      "sugestao": PaginaSugestao}[chave]
            pagina = classe(self)
            self._paginas[chave] = pagina
        return pagina

    def _mostrar_pagina(self, chave):
        for outra, pagina in self._paginas.items():
            if outra != chave:
                pagina.esconder()
        if chave != "maestria":
            self._pagina(chave).mostrar()
        self.pagina_atual = chave

    def guilda_mudou(self):
        """Entrou em outra guilda: recarrega a Guilda/o Ranking abertos."""
        for chave in ("guilda", "ranking"):
            pagina = getattr(self, "_paginas", {}).get(chave)
            if pagina is not None and pagina.visivel():
                pagina.carregar()

    def ver_conta(self, perfil):
        """A conta de outra pessoa, SO PARA VER (clique no HUB da Guilda).
        Abre na hora e carrega a conta em segundo plano."""
        from supabase_db import conta_da_guilda
        import guilda
        pagina = self._pagina("conta")
        pagina.definir(perfil, None)
        self._mostrar_pagina("conta")
        uid = perfil.get("user_id")

        def ao_terminar(ok, resultado):
            if pagina.perfil.get("user_id") != uid:
                return                # ja abriram outra conta
            if ok and resultado is not None:
                pagina.definir(perfil, guilda.abas_da_conta(resultado))
            else:
                pagina.definir(perfil, {}, erro="Não deu para carregar esta "
                               "conta agora. Tente de novo.")

        self._em_segundo_plano(lambda: conta_da_guilda(self.supabase, uid),
                               ao_terminar)

    # ------------------------------------------------- comparar (item 31)
    def pode_comparar(self, nome, abas):
        """O meu `nome` x o da conta aberta: os dois tem informacao?"""
        import comparacao
        return comparacao.pode_comparar(self._dados_personagem(nome),
                                        self._dados_personagem(nome, abas))

    def comparar_personagem(self, nome):
        """O `nome` da conta aberta na Guilda x o seu (so para ver)."""
        conta = self._paginas.get("conta")
        if conta is None or not conta.abas or not self.pode_comparar(nome, conta.abas):
            return
        self._rolagem_da_conta = conta.yview()[0]
        eu = {"nick": self.perfil_nick, "avatar": self.perfil_personagem,
              "nivel_chaser": self.nivel_chaser}
        self._pagina("comparar").definir(
            nome, eu, conta.perfil, self._dados_personagem(nome),
            self._dados_personagem(nome, conta.abas))
        self._mostrar_pagina("comparar")

    def voltar_para_conta(self):
        """Da comparacao para a conta da pessoa, no mesmo lugar da rolagem."""
        self._mostrar_pagina("conta")
        conta = self._paginas["conta"]
        conta.yview_moveto(getattr(self, "_rolagem_da_conta", 0.0))
        conta._fixar()

    # ---------------------------------------- arvore do Despertar (fase 1)
    def abrir_arvore(self, nome, abas=None, somente_ver=False):
        """A pagina da arvore do Despertar e da Libertacao de `nome`.
        `abas`: as da conta aberta na Guilda (com `somente_ver`)."""
        try:
            conta = self._paginas.get("conta")
            if somente_ver and conta is not None and conta.visivel():
                self._rolagem_da_conta = conta.yview()[0]
            pagina = self._pagina("arvore")
            pagina.definir(nome, self._dados_personagem(nome, abas), somente_ver,
                           abas=abas)
            self._mostrar_pagina("arvore")
            return pagina
        except Exception as erro:
            falha("[Arvore] abrir a pagina", erro)
            self.status(f"Erro ao abrir a árvore de {nome}: {erro}")
            return None

    def gravar_arvore(self, nome, nucleos, estado=None):
        """Grava a arvore (e os 4 contadores antigos, e o Estado se vier) na
        aba Geral. Marca modificado e redesenha o card; True se mudou.
        `nucleos=None` grava so o Estado. Nao salva no Supabase (quem chama
        decide quando)."""
        import arvore_despertar as arvore
        from config_app import ABA_GERAL
        from dados_app import _coluna_no_df
        df = self.dfs.get(ABA_GERAL)
        if df is None or df.empty or "Nome" not in df.columns:
            return False
        mascara = df["Nome"].astype(str) == str(nome)
        if not mascara.any():
            return False
        valores = {}
        coluna_estado = _coluna_no_df(df, "libertacao")
        if estado is not None and coluna_estado is None:
            return False        # nao ha onde guardar o Estado
        if estado is None:
            atual = df.loc[mascara, coluna_estado].iloc[0] if coluna_estado else ""
            estado_contas = arvore.estado(atual)
        else:
            estado_contas = valores["libertacao"] = str(estado)
        if nucleos is not None:
            # nucleos=None: so o Estado (arvore ainda nao anotada)
            valores.update({arvore.COLUNA_ARVORE: arvore.juntar(nucleos),
                            **arvore.contadores(nucleos, estado_contas)})
            # secao sem nenhuma cor anotada (a arvore ainda nao tem as
            # cores): o Epicos+ antigo continua, para nao virar 0
            for coluna, inicio, fim in (
                    ("nucleos_epicos", 0, arvore.TOTAL_DESPERTAR),
                    ("libertacao_epicos", arvore.TOTAL_DESPERTAR,
                     arvore.TOTAL_NUCLEOS)):
                if not any(p is not None and p.get("apoio") and p.get("cor")
                           for p in nucleos[inicio:fim]):
                    valores.pop(coluna, None)
        mudou = False
        for chave, valor in valores.items():
            coluna = _coluna_no_df(df, chave)
            if coluna is None:
                if chave != arvore.COLUNA_ARVORE:
                    continue
                # a coluna ainda nao veio do banco: cria vazia (opcional)
                coluna = ROTULO_ARVORE
                df[coluna] = ""
            if _mesmo_valor(df.loc[mascara, coluna].iloc[0], valor):
                continue
            if isinstance(valor, str) and df[coluna].dtype != object:
                df[coluna] = df[coluna].astype(object)
            df.loc[mascara, coluna] = valor
            mudou = True
        if mudou:
            self._marcar_modificado()
            try:
                self._atualizar_card(nome)
                # os contadores do Caminho da Maestria (Despertar/Libertacao
                # completos) tambem mudam na hora
                atualizar = getattr(self, "_atualizar_cards", None)
                if atualizar is not None:
                    atualizar()
            except Exception as erro:
                falha("[Arvore] redesenhar o card", erro)
            pagina = self._paginas.get("arvore")
            if pagina is not None and pagina.nome == str(nome) \
                    and not pagina.somente_ver:
                pagina.recarregar()
        return mudou

    def ir_para(self, chave):
        """Clique numa guia (ou Esc, que volta para a Maestria)."""
        try:
            if chave == "evolucao":
                # mostra na hora com o que ja tem; o historico atualiza em
                # segundo plano (abrir_evolucao)
                self.abrir_evolucao()
                return
            if chave == self.pagina_atual:
                return
            self._mostrar_pagina(chave)
            if chave == "maestria":
                self.canvas.focus_set()
        except Exception as erro:
            falha(f"[Guias] ir para {chave}", erro)
            self.status(f"Erro ao abrir {chave}: {erro}")
