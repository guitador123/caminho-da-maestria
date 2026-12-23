# -*- coding: utf-8 -*-
"""
O Visual Chase na sobreposicao (item 39): com a tela da colecao aberta no
jogo, o painel oferece salvar o nivel e os status que mudaram. Vale para a
conta toda: nao depende do personagem do painel.
"""

import tkinter as tk

import leitor_visual
import visual_chase as vc
from registro import falha

NOME_CURTO = {"nivel": "Nível", **{s[0]: s[2] for s in vc.STATUS}}
MAXIMO_DE_LINHAS = 6


def _plano(dados):
    """{"nivel": .., "ataque": .., ...} (tudo num nivel so)."""
    return {"nivel": dados["nivel"], **dados["status"]}


def _texto(chave, valor):
    return str(valor) if chave == "nivel" else vc.formatar(chave, valor)


class VisualNaTelaMixin:
    """Usado pela Sobreposicao."""

    def _iniciar_visual(self):
        self._visual = None              # a oferta: {"mudam": {chave: valor}, "faltam": [..]}
        self._visual_antes = {}          # a leitura anterior (cada valor vale na 2a vez)
        self._visual_print = None
        self._visual_ignorado = None
        self._visual_ocupado = False
        self._visual_salvando = False

    def _conferir_visual(self, area):
        """Um erro aqui nao para as outras leituras do ciclo."""
        try:
            self._ler_visual_na_tela(area)
        except tk.TclError:
            raise
        except Exception as erro:
            falha("[Sobreposicao] Visual Chase", erro)

    def _recorte_do_visual(self, area, caixa):
        """O pedaco `caixa` (em 1920x1080) do print do jogo, nessa escala."""
        import leitor_status
        gx, gy, gw, gh = area
        x1, y1, x2, y2 = leitor_status.escalar_caixa(caixa, gw, gh)
        return leitor_status.para_1080(
            self._print((gx + x1, gy + y1, gx + x2, gy + y2)),
            (caixa[2] - caixa[0], caixa[3] - caixa[1])).convert("RGB")

    def _ler_visual_na_tela(self, area):
        import leitor_status
        if not self.prefs.get("ler_status", True) or self.prefs.get("recolhida"):
            return
        # sem conta, offline ou carregando: nao ha onde salvar
        motivo = getattr(self.app, "_porque_nao_edita_visual", None)
        if motivo is None or motivo() or self._visual_ocupado or self._visual_salvando:
            return
        if area is None or not leitor_status.eh_16_9(*area[2:]):
            return
        if not leitor_visual.pode_ser(
                self._recorte_do_visual(area, leitor_visual.AREA_DAS_GUIAS)):
            self._visual_antes, self._visual_print = {}, None
            if self._visual is not None:
                self._visual = None                   # a tela fechou
                self.desenhar()
            return
        img = self._recorte_do_visual(area, leitor_visual.AREA)
        assinatura = hash(img.tobytes())
        if assinatura == self._visual_print:
            # a tela nao mudou: isso confirma a leitura
            self._confirmar_visual(self._visual_antes)
            return
        self._visual_ocupado = True

        def ao_terminar(ok, lido):
            self._visual_ocupado = False
            if ok:
                self._visual_print = assinatura
                self._confirmar_visual(_plano(lido) if lido else {})

        try:
            self.app._em_segundo_plano(lambda: leitor_visual.ler(img), ao_terminar)
        except Exception:
            self._visual_ocupado = False
            raise

    def _confirmar_visual(self, lido):
        """Oferece o que saiu igual em duas leituras e e diferente do app."""
        antes, self._visual_antes = self._visual_antes, lido
        certos = {c: v for c, v in lido.items() if v is not None and antes.get(c) == v}
        if not certos or self._visual_salvando:
            return                                    # ainda sem certeza
        no_app = _plano(self.app.visual_chase)
        mudam = {c: certos[c] for c in no_app if c in certos and certos[c] != no_app[c]}
        nova = ({"mudam": mudam, "faltam": [c for c in no_app if c not in certos]}
                if mudam and mudam != self._visual_ignorado else None)
        if nova != self._visual:
            self._visual = nova
            self.desenhar()

    # ------------------------------------------------------------- painel --
    def _desenhar_visual_lido(self, y):
        from sobreposicao import CORES, LARGURA
        c = self.canvas
        no_app = _plano(self.app.visual_chase)
        linhas = [f"{NOME_CURTO[k]}: {_texto(k, no_app[k])} → {_texto(k, v)}"
                  for k, v in self._visual["mudam"].items()]
        if len(linhas) > MAXIMO_DE_LINHAS:
            sobra = len(linhas) - MAXIMO_DE_LINHAS + 1
            linhas = linhas[:MAXIMO_DE_LINHAS - 1] + [f"e mais {sobra}"]
        faltam = self._visual["faltam"]
        rodape = ("Vale para a conta toda." if not faltam else
                  f"Sem ler: {NOME_CURTO[faltam[0]]}." if len(faltam) == 1 else
                  f"Sem ler: {len(faltam)} valores (ficam como estão).")
        altura = 28 + len(linhas) * 17 + 18 + 32
        c.create_rectangle(6, y, LARGURA - 6, y + altura, fill="#1c1636",
                           outline=CORES["roxo"])
        self._texto(14, y + 8, "VISUAL CHASE NO JOGO", 9, CORES["roxo"], "bold")
        yy = y + 28
        for linha in linhas:
            self._texto(14, yy, linha, 9, CORES["texto"], "bold")
            yy += 17
        self._texto(14, yy, rodape, 8, CORES["suave"])
        yy += 18
        self._botao(14, yy, "Salvando..." if self._visual_salvando else "Salvar",
                    self.salvar_visual, "salvar_visual", 110, fundo="#1f7a4d")
        self._botao(132, yy, "Ignorar", self.ignorar_visual, "ignorar_visual", 90)
        return y + altura + 8

    def salvar_visual(self):
        if not self._visual or self._visual_salvando:
            return
        novo = {**_plano(self.app.visual_chase), **self._visual["mudam"]}
        self._visual_salvando = True

        def terminou(erro):
            self._visual_salvando = False
            if erro:
                self.app.status(erro)                 # a oferta continua
            else:
                self._visual = None
            try:
                self.desenhar()
            except tk.TclError:
                pass                                  # o painel fechou

        self.desenhar()
        self.app.definir_visual({"nivel": novo.pop("nivel"), "status": novo}, terminou)

    def ignorar_visual(self):
        if self._visual and not self._visual_salvando:
            self._visual_ignorado = self._visual["mudam"]
            self._visual = None
            self.desenhar()
