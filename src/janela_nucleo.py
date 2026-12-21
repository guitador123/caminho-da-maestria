# -*- coding: utf-8 -*-
"""
Edicao a mao de um nucleo da arvore do Despertar e da Libertacao.

Abre ao clicar num nucleo da pagina da arvore (pagina_arvore.py). As setas
‹ › andam pelos 22 nucleos, na ordem do caminho.

  - principal: so "Desbloqueado";
  - apoio: Desbloqueado + o status (os 8 da lista daquela posicao), o valor
    (virgula ou ponto) e a cor (as 5 cores do jogo).

Desbloqueio em ordem: marcar um nucleo marca os anteriores da secao;
desmarcar desmarca os seguintes (arvore_despertar.marcar).

Cada mudanca vale na hora (app.gravar_arvore: a pagina e o card
redesenham). Incompleto (status sem valor, valor fora do intervalo, sem
cor) avisa e nao deixa trocar de nucleo nem fechar. Fechar (botao, X ou
Esc) salva no Supabase se algo mudou.
"""

import tkinter as tk

import customtkinter as ctk

import arvore_despertar as arvore
import caminhos
from card_personagem import CORES_RARIDADE
from dados_app import NOMES_RARIDADES
from janelas import centralizar_no_app
from pagina_arvore import estado_dos_dados, nome_do_nucleo, nucleos_dos_dados
from registro import falha

CORES = {
    "fundo": "#141221",
    "painel": "#1e1a30",
    "painel_borda": "#332d4d",
    "texto": "#f2f0fa",
    "suave": "#a49dc4",
    "fraco": "#6f688f",
    "roxo": "#8b5cf6",
    "verde": "#22c55e",
    "vermelho": "#f43f5e",
    "aviso": "#f5c451",
}
VAZIO = "– escolha –"
ESPERA_DIGITACAO = 350               # ms sem digitar para valer na arvore
# texto escuro nos botoes de cor clara
TEXTO_ESCURO = {"comum", "epico"}


class JanelaNucleo(ctk.CTkToplevel):
    """Um nucleo da arvore de um personagem."""

    def __init__(self, app, nome, indice):
        super().__init__(app)
        self.app = app
        self.nome = None
        self.indice = 0
        self.cor = None
        self.mudou = False
        self._job = None
        self.title("Árvore do Despertar")
        caminhos.aplicar_icone(self)
        self.geometry("560x420")
        self.resizable(False, False)
        self.configure(fg_color=CORES["fundo"])
        self.transient(app)
        centralizar_no_app(self, app)   # no monitor do app (item 25)
        self.protocol("WM_DELETE_WINDOW", self.fechar)
        self.bind("<Escape>", lambda e: self.fechar())

        topo = ctk.CTkFrame(self, fg_color="transparent")
        topo.pack(fill="x", padx=20, pady=(16, 2))
        estilo_seta = dict(width=36, height=32, corner_radius=8,
                           fg_color="#2a2440", hover_color="#372f52",
                           font=ctk.CTkFont(size=18, weight="bold"))
        ctk.CTkButton(topo, text="‹", command=lambda: self._andar(-1),
                      **estilo_seta).pack(side="left")
        self.titulo = ctk.CTkLabel(topo, text="",
                                   font=ctk.CTkFont(size=17, weight="bold"),
                                   text_color=CORES["texto"])
        self.titulo.pack(side="left", padx=12)
        ctk.CTkButton(topo, text="›", command=lambda: self._andar(1),
                      **estilo_seta).pack(side="right")
        self.subtitulo = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=12),
                                      text_color=CORES["suave"])
        self.subtitulo.pack(anchor="w", padx=22, pady=(0, 8))

        self.desbloqueado = ctk.CTkCheckBox(
            self, text="Desbloqueado", font=ctk.CTkFont(size=14, weight="bold"),
            text_color=CORES["texto"], fg_color=CORES["verde"],
            hover_color="#16a34a", border_color="#5b5378", command=self._marcou)
        self.desbloqueado.pack(anchor="w", padx=22, pady=(4, 6))
        self.valor_principal = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=13),
                                            text_color=CORES["suave"])

        # --- so nos apoios ---
        self.quadro_apoio = ctk.CTkFrame(self, fg_color="transparent")
        linha = ctk.CTkFrame(self.quadro_apoio, fg_color="transparent")
        linha.pack(fill="x", pady=4)
        ctk.CTkLabel(linha, text="Status", width=60, anchor="w",
                     font=ctk.CTkFont(size=13),
                     text_color=CORES["suave"]).pack(side="left")
        self.menu_status = ctk.CTkOptionMenu(
            linha, width=280, height=32, corner_radius=8,
            fg_color=CORES["painel"], button_color=CORES["roxo"],
            button_hover_color="#a78bfa", dropdown_fg_color=CORES["painel"],
            dropdown_hover_color="#3a3358", text_color=CORES["texto"],
            font=ctk.CTkFont(size=13), values=[VAZIO],
            command=lambda _v: self._mudou())
        self.menu_status.pack(side="left", padx=(6, 0))
        linha = ctk.CTkFrame(self.quadro_apoio, fg_color="transparent")
        linha.pack(fill="x", pady=4)
        ctk.CTkLabel(linha, text="Valor", width=60, anchor="w",
                     font=ctk.CTkFont(size=13),
                     text_color=CORES["suave"]).pack(side="left")
        self.entrada_valor = ctk.CTkEntry(
            linha, width=120, height=32, corner_radius=8,
            fg_color=CORES["painel"], border_color=CORES["painel_borda"],
            text_color=CORES["texto"], font=ctk.CTkFont(size=13))
        self.entrada_valor.pack(side="left", padx=(6, 0))
        self.entrada_valor.bind("<KeyRelease>", lambda e: self._digitou())
        self.entrada_valor.bind("<Return>", lambda e: self._mudou())
        self.entrada_valor.bind("<FocusOut>", lambda e: self._mudou())
        self.faixa = ctk.CTkLabel(linha, text="", font=ctk.CTkFont(size=12),
                                  text_color=CORES["fraco"])
        self.faixa.pack(side="left", padx=10)
        linha = ctk.CTkFrame(self.quadro_apoio, fg_color="transparent")
        linha.pack(fill="x", pady=4)
        ctk.CTkLabel(linha, text="Cor", width=60, anchor="w",
                     font=ctk.CTkFont(size=13),
                     text_color=CORES["suave"]).pack(side="left")
        self.botoes_cor = {}
        for chave in arvore.ORDEM_RARIDADE:
            botao = ctk.CTkButton(
                linha, text=NOMES_RARIDADES[chave], width=82, height=30,
                corner_radius=8, fg_color=CORES_RARIDADE[chave],
                hover_color=CORES_RARIDADE[chave],
                text_color="#141221" if chave in TEXTO_ESCURO else "#ffffff",
                border_color="#ffffff", border_width=0,
                font=ctk.CTkFont(size=12, weight="bold"),
                command=lambda c=chave: self.escolher_cor(c))
            botao.pack(side="left", padx=(6, 0))
            self.botoes_cor[chave] = botao
        self.ideal = ctk.CTkLabel(self.quadro_apoio, text="", anchor="w",
                                  font=ctk.CTkFont(size=12, weight="bold"),
                                  text_color="#c4b5fd")
        self.ideal.pack(fill="x", pady=(8, 0))

        self.erro = ctk.CTkLabel(self, text="", height=18, anchor="w",
                                 justify="left", wraplength=510,
                                 font=ctk.CTkFont(size=12, weight="bold"),
                                 text_color=CORES["vermelho"])
        self.aviso = ctk.CTkLabel(self, text="", anchor="w", justify="left",
                                  wraplength=510, font=ctk.CTkFont(size=12),
                                  text_color=CORES["aviso"])

        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(side="bottom", fill="x", padx=20, pady=(8, 16))
        ctk.CTkButton(barra, text="Salvar e fechar", width=170, height=40,
                      corner_radius=10, fg_color=CORES["verde"],
                      hover_color="#16a34a", text_color="#08130d",
                      font=ctk.CTkFont(size=14, weight="bold"),
                      command=self.fechar).pack(side="right")
        ctk.CTkLabel(barra, text="Vale na hora · bolinha branca = perfeito",
                     font=ctk.CTkFont(size=11),
                     text_color=CORES["fraco"]).pack(side="left")

        self.mostrar(nome, indice)
        self.after(80, self._focar)

    # ------------------------------------------------------------ dados --
    def _dados(self):
        return self.app._dados_personagem(self.nome)

    def _nucleos(self):
        return nucleos_dos_dados(self._dados())

    def _apoio(self):
        return arvore.NUCLEOS[self.indice]["tipo"] == "apoio"

    def _lista(self):
        return arvore.LISTAS[arvore.NUCLEOS[self.indice]["lista"]]

    def _escolhido(self):
        """(chave do status ou None, texto do valor, cor ou None)."""
        nome = self.menu_status.get()
        chave = next((c for c, n, *_r in self._lista() if n == nome), None)
        return chave, self.entrada_valor.get().strip(), self.cor

    def _erro_atual(self):
        if not self._apoio() or not self.desbloqueado.get():
            return None
        status, valor, cor = self._escolhido()
        if not status and not valor and not cor:
            return None                    # desbloqueado, sem dados: vale
        return arvore.validar_apoio(self.indice, status, valor, cor)

    def valido(self):
        """O nucleo pode ficar como esta? (mostra o erro)"""
        erro = self._erro_atual()
        try:
            self.erro.configure(text=erro or "")
            self.entrada_valor.configure(
                border_color=CORES["vermelho"] if erro else CORES["painel_borda"])
        except tk.TclError:
            pass                      # janela ja fechada
        return erro is None

    def _viva(self):
        try:
            return bool(self.winfo_exists())
        except tk.TclError:
            return False

    # ------------------------------------------------------------ acoes --
    def _aplicar(self):
        """Grava na arvore (se estiver valido) e atualiza a pagina e o card."""
        if not self._viva():
            return                    # o FocusOut chega depois de fechar
        if self._job is not None:
            try:
                self.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None
        self._pintar_dica()
        if not self.valido():
            return
        antes = self._nucleos()
        nucleos = arvore.marcar(antes, self.indice,
                                bool(self.desbloqueado.get()))
        if self.desbloqueado.get() and self._apoio():
            status, valor, cor = self._escolhido()
            if status:
                nucleos[self.indice] = {
                    "apoio": True, "status": status,
                    "valor": float(valor.replace(",", ".")), "cor": cor}
            else:
                nucleos[self.indice] = {"apoio": True, "status": None,
                                        "valor": None, "cor": None}
        if nucleos == antes:
            return                    # nada mudou: nao anota uma arvore antiga
        try:
            if self.app.gravar_arvore(self.nome, nucleos):
                self.mudou = True
        except Exception as erro:
            falha("[Arvore] gravar o nucleo", erro)

    def _marcou(self):
        self._habilitar()
        self._aplicar()

    def _mudou(self):
        self._aplicar()

    def _digitou(self):
        """Digitando: valida na hora e so grava quando parar."""
        if not self._viva():
            return
        self.valido()
        if self._job is not None:
            try:
                self.after_cancel(self._job)
            except tk.TclError:
                pass
        self._job = self.after(ESPERA_DIGITACAO, self._aplicar)

    def escolher_cor(self, chave):
        self.cor = chave if chave in NOMES_RARIDADES else None
        self._pintar_cores()
        self._aplicar()

    # --------------------------------------------------------------- tela --
    def _pintar_cores(self):
        for chave, botao in self.botoes_cor.items():
            botao.configure(border_width=3 if chave == self.cor else 0)

    def _pintar_dica(self):
        if not self._apoio():
            return
        ideal = arvore.perfeito(self.nome, self.indice)
        status, _valor, _cor = self._escolhido()
        if status == ideal:
            texto = "● Status perfeito para esta posição"
        else:
            texto = f"O ideal aqui é {arvore.nome_status(ideal)}"
        info = next((i for i in self._lista() if i[0] == status), None)
        faixa = ""
        if info:
            suf = "%" if info[4] else ""
            faixa = (f"{arvore._fmt_limite(info[2])}{suf} ~ "
                     f"{arvore._fmt_limite(info[3])}{suf}")
        try:
            self.ideal.configure(text=texto)
            self.faixa.configure(text=faixa)
        except tk.TclError:
            pass

    def _habilitar(self):
        estado = "normal" if self.desbloqueado.get() else "disabled"
        self.menu_status.configure(state=estado)
        self.entrada_valor.configure(state=estado)
        for botao in self.botoes_cor.values():
            botao.configure(state=estado)

    def mostrar(self, nome, indice):
        """Troca o nucleo mostrado (a janela continua aberta)."""
        self.nome = str(nome)
        self.indice = int(indice) % arvore.TOTAL_NUCLEOS
        n = arvore.NUCLEOS[self.indice]
        dados = self._dados()
        pos = nucleos_dos_dados(dados)[self.indice]
        secao = "Despertar" if n["secao"] == "despertar" else "Libertação"
        self.titulo.configure(text=f"{self.nome}  ·  {nome_do_nucleo(self.indice)}")
        self.subtitulo.configure(
            text=f"{secao}  ·  núcleo {self.indice + 1} de {arvore.TOTAL_NUCLEOS}"
                 "  ·  as setas trocam de núcleo")
        if pos is None:
            self.desbloqueado.deselect()
        else:
            self.desbloqueado.select()
        self.erro.pack_forget()
        self.aviso.pack_forget()
        if n["tipo"] == "principal":
            self.quadro_apoio.pack_forget()
            self.valor_principal.configure(text=f"Núcleo principal: {n['valor']}")
            self.valor_principal.pack(anchor="w", padx=22, pady=(2, 0))
            self.cor = None
        else:
            self.valor_principal.pack_forget()
            self.quadro_apoio.pack(fill="x", padx=20)
            # habilita antes de preencher (desabilitado nao aceita texto)
            for w in (self.menu_status, self.entrada_valor):
                w.configure(state="normal")
            nomes = [item[1] for item in self._lista()]
            self.menu_status.configure(values=[VAZIO] + nomes)
            self.entrada_valor.delete(0, "end")
            if pos is not None and pos.get("status"):
                self.menu_status.set(arvore.nome_status(pos["status"]))
                self.entrada_valor.insert(0, arvore._formatar_valor(pos["valor"])
                                          .replace(".", ","))
                self.cor = pos.get("cor")
            else:
                self.menu_status.set(VAZIO)
                self.cor = None
            self._pintar_cores()
            self._habilitar()
            self._pintar_dica()
        self.erro.pack(fill="x", padx=22, pady=(8, 0))
        if (self.indice >= arvore.TOTAL_DESPERTAR
                and estado_dos_dados(dados) != "VERDADEIRO"):
            self.aviso.configure(text="Libertação ainda não feita: este núcleo "
                                      "fica guardado, mas não conta na nota.")
            self.aviso.pack(fill="x", padx=22, pady=(2, 0))
        self.valido()
        try:
            self.lift()
        except tk.TclError:
            pass                      # janela ja fechada

    def _andar(self, passo):
        self._aplicar()
        if not self.valido():
            return                     # incompleto: nao sai do nucleo
        self.mostrar(self.nome, (self.indice + passo) % arvore.TOTAL_NUCLEOS)

    def _focar(self):
        try:
            self.lift()
            self.focus_force()
        except tk.TclError:
            pass                      # janela ja fechada

    def fechar(self):
        """Fecha; se algo mudou, salva no Supabase. Incompleto nao fecha."""
        self._aplicar()
        if not self.valido():
            return
        mudou = self.mudou
        try:
            self.destroy()
        except tk.TclError:
            pass
        if mudou and getattr(self.app, "usar_supabase", False):
            self.app.salvar_supabase()
        elif mudou:
            self.app.status(f"{self.nome}: árvore do Despertar alterada.")
