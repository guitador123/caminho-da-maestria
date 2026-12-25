# -*- coding: utf-8 -*-
"""
A faixa "Visual Chase" da tela principal (item 39): o nivel da colecao de
visuais e os 12 status com atual / maximo. Clicar abre a edicao
(janela_visual.py); as regras ficam em visual_chase.py.
"""

import os
import tkinter as tk

from PIL import Image, ImageDraw, ImageTk

import caminhos
import tema_visual as tv
import visual_chase as vc
from registro import falha

TAG = "visual_chase"
OURO = "#f5c451"
TRILHO = "#342d52"
APAGADO = "#8c85ab"


class VisualChaseMixin:
    """Estado: `visual_chase` (sempre normalizado) e `_visual_lido` (veio do
    banco ou da copia; sem isso nao deixa editar, para nao gravar zeros por
    cima do que a pessoa ja tinha)."""

    def _aplicar_visual(self, perfil):
        """Le o Visual Chase da linha do perfil (banco ou copia offline)."""
        if "visual_chase" not in perfil:
            return
        self.visual_chase = vc.normalizar(perfil["visual_chase"])
        self._visual_lido = True
        self._desenhar_visual()

    # ------------------------------------------------------------ desenho --
    def _desenhar_visual(self):
        lay = getattr(self, "lay", None)
        if lay is None:
            return
        try:
            self._desenhar_faixa_visual(lay)
            self._elevar_abas()
        except tk.TclError:
            pass                      # janela ja fechada
        except Exception as erro:
            falha("[Visual Chase] desenhar a faixa", erro)

    def _desenhar_faixa_visual(self, lay):
        canvas = self.canvas
        canvas.delete(TAG)
        dados = self.visual_chase
        x1, y1, x2, y2 = lay.caixa(tv.VISUAL_FAIXA)
        # as imagens da vez (as antigas sao soltas junto com os itens)
        fotos = [ImageTk.PhotoImage(self._vidro_visual(
            int(x2 - x1), int(y2 - y1), lay.f(16)))]
        canvas.create_image(x1, y1, anchor="nw", image=fotos[0], tags=(TAG,))

        meio = (y1 + y2) / 2
        emblema = self._emblema_visual(lay.f(76), dados["nivel"])
        if emblema is not None:
            fotos.append(ImageTk.PhotoImage(emblema))
            canvas.create_image(x1 + lay.w(52), meio, image=fotos[-1], tags=(TAG,))
        self._fotos_visual = fotos

        tx = x1 + lay.w(102)
        self._texto(tx, y1 + lay.h(24), "VISUAL CHASE", 12, peso="bold",
                    cor=tv.CORES["suave"], tags=(TAG,))
        self._texto(tx, y1 + lay.h(40), str(dados["nivel"]), 28, peso="bold",
                    tags=(TAG,))
        self._texto(tx, y1 + lay.h(92), "nível da coleção", 10,
                    cor=tv.CORES["suave"], tags=(TAG,))
        self._texto(tx, y1 + lay.h(111),
                    f"{vc.completos(dados)} de {len(vc.STATUS)} completos", 10,
                    peso="bold", cor=OURO, tags=(TAG,))
        lx = x1 + lay.w(244)
        canvas.create_line(lx, y1 + lay.h(16), lx, y2 - lay.h(16),
                           fill="#4a4170", tags=(TAG,))

        largura, vao = lay.w(240), lay.w(20)
        for i, status in enumerate(vc.STATUS):
            self._linha_visual(lay, lx + lay.w(18) + (i // 4) * (largura + vao),
                               y1 + lay.h(13 + (i % 4) * 34), largura, status,
                               dados["status"][status[0]])

        canvas.tag_bind(TAG, "<Button-1>", lambda e: self._abrir_visual())
        canvas.tag_bind(TAG, "<Enter>", lambda e: canvas.configure(cursor="hand2"))
        canvas.tag_bind(TAG, "<Leave>", lambda e: canvas.configure(cursor=""))

    def _linha_visual(self, lay, x, y, largura, status, valor):
        """Nome, atual / maximo e a barrinha de um status."""
        chave, _nome, curto, maximo, _pct = status
        cheio = vc.completo(chave, valor)
        peso = "bold" if cheio else "normal"
        self._texto(x, y, curto, 10, peso=peso, tags=(TAG,),
                    cor=OURO if cheio else tv.CORES["suave"])
        fim = f" / {vc.formatar(chave, maximo)}"
        self._texto(x + largura, y, fim, 10, peso=peso, anchor="ne", tags=(TAG,),
                    cor=OURO if cheio else APAGADO)
        self._texto(x + largura - self._fonte_obj(10, peso).measure(fim), y,
                    vc.formatar(chave, valor), 10, peso="bold", anchor="ne",
                    tags=(TAG,), cor=OURO if cheio else tv.CORES["texto"])
        yb, grossura = y + lay.h(23), max(2, lay.f(4))
        self.canvas.create_line(x, yb, x + largura, yb, fill=TRILHO,
                                width=grossura, capstyle="round", tags=(TAG,))
        parte = vc.fracao(chave, valor)
        if parte:
            self.canvas.create_line(
                x, yb, x + largura * parte, yb, width=grossura,
                fill=OURO if cheio else tv.CORES["roxo"], capstyle="round",
                tags=(TAG,))

    @staticmethod
    def _vidro_visual(largura, altura, raio):
        """O mesmo vidro dos cartoes (aqui num item proprio: a faixa passa do
        fim da janela, onde a imagem dos paineis acaba)."""
        img = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
        ImageDraw.Draw(img).rounded_rectangle(
            (0, 0, largura - 1, altura - 1), radius=raio,
            fill=tv.CORES["vidro"] + (tv.CORES["vidro_alfa"],),
            outline=tv.CORES["vidro_borda"] + (tv.CORES["vidro_borda_alfa"],))
        return img

    @staticmethod
    def _emblema_visual(lado, nivel):
        caminho = os.path.join(caminhos.assets_dir(), "assets",
                               f"visual_chase_{vc.insignia(nivel)}.png")
        try:
            with Image.open(caminho) as img:
                return img.convert("RGBA").resize((lado, lado), Image.LANCZOS)
        except Exception as erro:
            falha("[Visual Chase] abrir o emblema", erro)
            return None

    # ------------------------------------------------------------- edicao --
    def _porque_nao_edita_visual(self):
        """'' quando da para editar; senao a mensagem para a pessoa."""
        if not self.usar_supabase or not self.user_id:
            return "Entre na sua conta para anotar o Visual Chase."
        if getattr(self, "offline", False):
            return "Sem internet: o Visual Chase só pode ser editado online."
        if getattr(self, "_carregando_conta", False):
            return "Aguarde: a sua conta ainda está carregando."
        if not self._visual_lido:
            return ("Não deu para ler o Visual Chase da sua conta. "
                    "Feche e abra o app para tentar de novo.")
        return ""

    def _abrir_visual(self):
        motivo = self._porque_nao_edita_visual()
        if motivo:
            self.status(motivo)
            return None
        try:
            aberta = getattr(self, "_janela_visual", None)
            if aberta is not None and aberta.winfo_exists():
                aberta.lift()
                return aberta
            from janela_visual import JanelaVisualChase
            self._janela_visual = JanelaVisualChase(self)
            return self._janela_visual
        except Exception as erro:
            falha("[Visual Chase] abrir a edicao", erro)
            self.status(f"Erro ao abrir o Visual Chase: {erro}")
            return None

    def definir_visual(self, dados, ao_terminar):
        """Grava no banco em segundo plano; `ao_terminar(mensagem_de_erro)`
        ('' = gravou). A tela so muda depois de gravar."""
        motivo = self._porque_nao_edita_visual()
        if motivo:
            ao_terminar(motivo)
            return
        from supabase_db import salvar_perfil
        novos = vc.normalizar(dados)
        supabase, user_id = self.supabase, self.user_id

        def terminou(ok, gravou):
            if not (ok and gravou):
                ao_terminar("Não deu para salvar agora (sem internet?).")
                return
            self.visual_chase = novos
            self._desenhar_visual()
            # com alteracao pendente a copia sai no proximo salvamento
            if not self.modified:
                self._guardar_copia(pendente=False)
            self.status("Visual Chase salvo.")
            ao_terminar("")

        self._em_segundo_plano(
            lambda: salvar_perfil(supabase, user_id, {"visual_chase": novos}),
            terminou)
