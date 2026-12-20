# -*- coding: utf-8 -*-
"""
A pagina "Comparar" (item 31): o seu personagem x o mesmo personagem de um
membro da guilda, lado a lado. So para ver. Abre pelo botao em cima do card,
na conta da pessoa; as regras ficam em comparacao.py.
"""

import os
from tkinter import font as tkfont

from PIL import Image, ImageTk

import caminhos
import comparacao
import guilda
import tema_visual as tv
from card_personagem import caminho_retrato, retrato_pronto
from dados_app import _num
from paginas import TOPO_ABAS, PaginaBase, _vidro, avatar_de

VERDE = "#4ade80"
DOURADO = "#f5c451"
APAGADO = "#8f87ad"


class PaginaComparar(PaginaBase):

    CHAVE = "guilda"              # a guia acesa continua sendo a Guilda
    LARGURA = 980

    def __init__(self, app):
        super().__init__(app)
        self.personagem = ""
        self.eu, self.outro = {}, {}
        self.secoes = []

    def definir(self, personagem, eu, outro, meus, deles):
        """`eu`/`outro`: perfis {nick, avatar, nivel_chaser}; `meus`/`deles`:
        os dados do card."""
        self.personagem = personagem
        self.eu, self.outro = dict(eu or {}), dict(outro or {})
        self.secoes = comparacao.comparar(meus, deles)

    # --------------------------------------------------------- desenho
    def _cabe(self, texto, tamanho, peso, largura):
        """Corta com "…" o que nao cabe na largura."""
        fonte = tkfont.Font(family="Segoe UI", size=tamanho, weight=peso)
        if fonte.measure(texto) <= largura:
            return texto
        while texto and fonte.measure(texto + "…") > largura:
            texto = texto[:-1]
        return texto.rstrip() + "…"

    def desenhar_conteudo(self, lay, largura, altura):
        util = min(largura - 2 * lay.f(24), lay.w(self.LARGURA))
        x0, cx = (largura - util) / 2, largura / 2
        y = lay.y(TOPO_ABAS) + lay.f(34 + 8) + lay.f(20)
        nome = guilda.nome_do_perfil(self.outro)
        self._botao("voltar", x0, y, self._cabe(
            f"‹  Voltar para a conta de {nome}", lay.f(13), "bold", util * 0.7),
            self.app.voltar_para_conta, lay, cheio=True)
        y += lay.f(36) + lay.f(16)
        y = self._cabecalho(x0, cx, y, util, lay) + lay.f(22)
        for indice, (titulo, linhas) in enumerate(self.secoes):
            y = self._secao(indice, titulo, linhas, x0, cx, y, util, lay)
        self._texto(cx, y, "Verde = quem está na frente. \"—\" = não "
                    "preenchido. Fragmentos, acessórios e dungeons não contam "
                    "no placar.", lay.f(12), tv.CORES["suave"], anchor="n")
        return y + lay.f(50)

    def _cabecalho(self, x0, cx, y, util, lay):
        alto = lay.f(190)
        self._fotos["cab"] = ImageTk.PhotoImage(_vidro(util, alto, lay.f(14), 205))
        self.create_image(x0, y, anchor="nw", image=self._fotos["cab"])
        # o personagem no meio
        pasta = os.path.join(caminhos.assets_dir(), "assets", "personagens")
        retrato = caminho_retrato(self.personagem, pasta)
        if retrato:
            self._fotos["retrato"] = ImageTk.PhotoImage(
                retrato_pronto(retrato, lay.f(150), lay.f(138)))
            self.create_image(cx, y + lay.f(148), anchor="s",
                              image=self._fotos["retrato"])
        self._texto(cx, y + lay.f(152), self.personagem, lay.f(19), "#ffffff",
                    "bold", anchor="n")
        # os dois lados
        eu, outro = comparacao.placar(self.secoes)
        lado = lay.f(64)
        livre = util / 2 - lay.f(90) - lado - 2 * lay.f(18)
        for chave, perfil, pontos, rival, sinal in (
                ("eu", self.eu, eu, outro, 1), ("outro", self.outro, outro, eu, -1)):
            ancora = "nw" if sinal == 1 else "ne"
            xf = (x0 + lay.f(18)) if sinal == 1 else (x0 + util - lay.f(18))
            xt = xf + sinal * (lado + lay.f(14))
            self._fotos["foto_" + chave] = ImageTk.PhotoImage(avatar_de(perfil, lado))
            self.create_image(xf, y + lay.f(24), anchor=ancora,
                              image=self._fotos["foto_" + chave])
            nome = guilda.nome_do_perfil(perfil)
            self._texto(xt, y + lay.f(22), "VOCÊ" if sinal == 1 else "GUILDA",
                        lay.f(11), "#a78bfa", "bold", anchor=ancora)
            self._texto(xt, y + lay.f(38), self._cabe(nome, lay.f(17), "bold", livre),
                        lay.f(17), "#ffffff", "bold", anchor=ancora)
            self._texto(xt, y + lay.f(64), f"Lv. {_num(perfil.get('nivel_chaser'))}",
                        lay.f(13), DOURADO, "bold", anchor=ancora)
            self._texto(xf, y + lay.f(112), str(pontos), lay.f(32),
                        VERDE if pontos > rival else "#ffffff", "bold",
                        anchor=ancora, tags=(f"placar_{chave}",))
            self._texto(xf, y + lay.f(156), "na frente", lay.f(12),
                        tv.CORES["suave"], anchor=ancora)
        return y + alto

    def _secao(self, indice, titulo, linhas, x0, cx, y, util, lay):
        passo, topo = lay.f(32), lay.f(42)
        alto = topo + passo * len(linhas) + lay.f(10)
        painel = _vidro(util, alto, lay.f(14), 205)
        # linhas alternadas, para o olho nao se perder
        faixa = Image.new("RGBA", (int(util - 2 * lay.f(8)), passo), (255, 255, 255, 12))
        for n in range(0, len(linhas), 2):
            painel.alpha_composite(faixa, (lay.f(8), topo + n * passo))
        self._fotos[f"secao_{indice}"] = ImageTk.PhotoImage(painel)
        self.create_image(x0, y, anchor="nw", image=self._fotos[f"secao_{indice}"])
        self._texto(cx, y + lay.f(13), titulo, lay.f(13), "#a78bfa", "bold",
                    anchor="n")
        meio = lay.f(115)                        # metade da coluna do rotulo
        livre = util / 2 - meio - lay.f(18)
        for n, linha in enumerate(linhas):
            yy = y + topo + n * passo + passo / 2
            self._texto(cx, yy, linha["rotulo"], lay.f(12), tv.CORES["suave"],
                        anchor="center")
            for sinal, campo in ((1, "meu"), (-1, "dele")):
                venceu = linha["vencedor"] == sinal
                texto = linha[campo]
                cor = (VERDE if venceu else APAGADO
                       if texto == comparacao.VAZIO else "#ffffff")
                peso = "bold" if venceu else "normal"
                diferenca = linha["diferenca"] if venceu else ""
                item = self._texto(
                    cx - sinal * meio, yy,
                    self._cabe(texto, lay.f(14), peso, livre), lay.f(14), cor,
                    peso, anchor="e" if sinal == 1 else "w")
                if diferenca:
                    x1, _y1, x2, _y2 = self.bbox(item)
                    self._texto(x1 - lay.f(10) if sinal == 1 else x2 + lay.f(10),
                                yy, diferenca, lay.f(11), VERDE,
                                anchor="e" if sinal == 1 else "w")
        return y + alto + lay.f(16)
