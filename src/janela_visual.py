# -*- coding: utf-8 -*-
"""Janela de edicao do Visual Chase (item 39): o nivel da colecao e o valor
atual dos 12 status (o maximo e fixo). Erro aparece dentro da janela."""

import tkinter as tk

import customtkinter as ctk

import caminhos
import visual_chase as vc
from janela_nivel import CORES
from janelas import centralizar_no_app

OURO = "#f5c451"
BORDA = "#5c5482"


class JanelaVisualChase(ctk.CTkToplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Visual Chase")
        caminhos.aplicar_icone(self)
        self.geometry("720x500")
        self.resizable(False, False)
        self.configure(fg_color=CORES["fundo"])
        self.transient(app)
        centralizar_no_app(self, app)
        self._salvando = False
        self.erro_var = tk.StringVar(value="")
        self.entradas, self._nomes, self._maximos = {}, {}, {}
        dados = app.visual_chase

        ctk.CTkLabel(self, text="VISUAL CHASE", text_color=CORES["texto"],
                     font=ctk.CTkFont(size=20, weight="bold")
                     ).pack(anchor="w", padx=24, pady=(18, 0))
        ctk.CTkLabel(self, text="Digite o valor que aparece no jogo. No máximo, "
                     "fica amarelo.", text_color=CORES["suave"],
                     font=ctk.CTkFont(size=13)).pack(anchor="w", padx=24)

        linha = ctk.CTkFrame(self, fg_color="transparent")
        linha.pack(fill="x", padx=24, pady=(12, 10))
        ctk.CTkLabel(linha, text="Nível da coleção", text_color=CORES["texto"],
                     font=ctk.CTkFont(size=15, weight="bold")).pack(side="left")
        self.entrada_nivel = ctk.CTkEntry(
            linha, width=110, height=36, justify="center", corner_radius=9,
            fg_color=CORES["painel"], border_color=BORDA,
            text_color=CORES["texto"], font=ctk.CTkFont(size=17, weight="bold"))
        self.entrada_nivel.insert(0, str(dados["nivel"]))
        self.entrada_nivel.pack(side="left", padx=16)

        grade = ctk.CTkFrame(self, fg_color="transparent")
        grade.pack(fill="x", padx=24)
        metade = len(vc.STATUS) // 2
        for i, status in enumerate(vc.STATUS):
            self._linha(grade, i % metade, (i // metade) * 3, status,
                        dados["status"][status[0]])

        ctk.CTkLabel(self, textvariable=self.erro_var, text_color=CORES["erro"],
                     wraplength=660, justify="left",
                     font=ctk.CTkFont(size=12, weight="bold")
                     ).pack(anchor="w", padx=24, pady=(8, 0))
        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(side="bottom", fill="x", padx=24, pady=(0, 18))
        self.bt_salvar = ctk.CTkButton(
            barra, text="Salvar", width=140, height=40, corner_radius=10,
            fg_color=CORES["roxo"], hover_color="#7c3aed",
            text_color=CORES["texto"], font=ctk.CTkFont(size=15, weight="bold"),
            command=self._salvar)
        self.bt_salvar.pack(side="right")
        ctk.CTkButton(barra, text="Cancelar", width=110, height=40,
                      corner_radius=10, fg_color="#2a2440",
                      hover_color="#372f52", text_color=CORES["texto"],
                      font=ctk.CTkFont(size=14), command=self.destroy
                      ).pack(side="right", padx=(0, 12))
        self.bind("<Return>", lambda e: self._salvar())
        self.bind("<Escape>", lambda e: self.destroy())
        self.after(80, self._focar)

    def _linha(self, pai, linha, coluna, status, valor):
        chave, nome, _curto, maximo, _pct = status
        texto = nome.replace("Redução de Dano Crítico Recebido",
                             "Red. Dano Crít. Recebido")
        folga = (0, 0) if coluna == 0 else (22, 0)
        self._nomes[chave] = ctk.CTkLabel(pai, text=texto, anchor="w", width=172,
                                          font=ctk.CTkFont(size=13))
        self._nomes[chave].grid(row=linha, column=coluna, sticky="w", padx=folga,
                                pady=5)
        entrada = ctk.CTkEntry(pai, width=70, height=30, justify="center",
                               corner_radius=8, fg_color=CORES["painel"],
                               font=ctk.CTkFont(size=13, weight="bold"))
        entrada.insert(0, vc.formatar(chave, valor).rstrip("%"))
        entrada.grid(row=linha, column=coluna + 1, padx=(0, 8))
        entrada.bind("<KeyRelease>", lambda e, c=chave: self._pintar(c))
        self.entradas[chave] = entrada
        self._maximos[chave] = ctk.CTkLabel(
            pai, text=f"/ {vc.formatar(chave, maximo)}", anchor="w", width=64,
            font=ctk.CTkFont(size=13))
        self._maximos[chave].grid(row=linha, column=coluna + 2, sticky="w")
        self._pintar(chave)

    def _pintar(self, chave):
        """Amarelo no maximo; borda vermelha se nao da para aceitar."""
        valor, erro = vc.ler_valor(chave, self.entradas[chave].get())
        cheio = not erro and vc.completo(chave, valor)
        self._nomes[chave].configure(text_color=OURO if cheio else CORES["suave"])
        self._maximos[chave].configure(text_color=OURO if cheio else CORES["suave"])
        self.entradas[chave].configure(
            text_color=OURO if cheio else CORES["texto"],
            border_color=CORES["erro"] if erro else OURO if cheio else BORDA)

    def _focar(self):
        try:
            self.entrada_nivel.focus_set()
            self.entrada_nivel.select_range(0, "end")
        except tk.TclError:
            pass                      # janela ja fechada

    def _recusar(self, entrada, erro):
        self.erro_var.set(erro)
        entrada.focus_set()
        entrada.select_range(0, "end")

    def _salvar(self):
        if self._salvando:
            return
        nivel, erro = vc.ler_nivel(self.entrada_nivel.get())
        if erro:
            self._recusar(self.entrada_nivel, erro)
            return
        valores = {}
        for chave, entrada in self.entradas.items():
            valores[chave], erro = vc.ler_valor(chave, entrada.get())
            if erro:
                self._recusar(entrada, erro)
                return
        self._salvando = True
        self.erro_var.set("")
        self.bt_salvar.configure(state="disabled", text="Salvando...")
        self.app.definir_visual({"nivel": nivel, "status": valores},
                                self._terminou)

    def _terminou(self, erro):
        try:
            if not self.winfo_exists():
                return
            if not erro:
                self.destroy()
                return
            self._salvando = False
            self.bt_salvar.configure(state="normal", text="Salvar")
            self.erro_var.set(erro)
        except tk.TclError:
            pass                      # fechou enquanto salvava
