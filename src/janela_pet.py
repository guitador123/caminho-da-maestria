# -*- coding: utf-8 -*-
"""
Edicao rapida do pet do Sistema de Recompensa (item 20).

Abre ao clicar na faixa do pet no card (ou no botao "Pet de Recompensa" da
janela do personagem). As setas passam para o personagem anterior/seguinte
sem fechar.

Quem tem pet precisa dizer a TEMPORADA (1 a 11) e o NOME: com um dos dois
faltando, a janela avisa e nao deixa trocar de personagem nem fechar
(complete, ou marque "Nao tem").

Cada escolha valida vale na hora (o card atualiza). Fechar (botao, X ou
Esc) salva no Supabase se algo mudou.
"""

import tkinter as tk

import customtkinter as ctk

from janelas import centralizar_no_app

import caminhos
from config_app import ABA_GERAL, ROTULOS_COLUNAS
from dados_app import (COLUNA_PET, NOME_PET_MAXIMO, TEMPORADAS_PET,
                       juntar_pet, ler_pet, validar_pet)
from opcoes import coluna_banco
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
    "pet": "#5eead4",
}

TEM = "Tem"
NAO_TEM = "Não tem"
SEM_TEMPORADA = "–"        # "-": temporada nao escolhida


def rotulo_temporada(numero):
    return f"Temporada {numero}"


TEMPORADAS = [rotulo_temporada(n) for n in TEMPORADAS_PET]


class JanelaPet(ctk.CTkToplevel):
    """O pet do Sistema de Recompensa de um personagem."""

    def __init__(self, app, nome):
        super().__init__(app)
        self.app = app
        self.nome = None
        self.mudou = False
        self._agendado = None
        self.title("Pet do Sistema de Recompensa")
        caminhos.aplicar_icone(self)
        self.geometry("420x330")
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
                                   font=ctk.CTkFont(size=18, weight="bold"),
                                   text_color=CORES["texto"])
        self.titulo.pack(side="left", padx=12)
        ctk.CTkButton(topo, text="›", command=lambda: self._andar(1),
                      **estilo_seta).pack(side="right")
        ctk.CTkLabel(self, text="As setas trocam de personagem",
                     font=ctk.CTkFont(size=12), text_color=CORES["suave"]
                     ).pack(anchor="w", padx=22, pady=(0, 8))

        def rotulo(texto):
            ctk.CTkLabel(self, text=texto,
                         font=ctk.CTkFont(size=12, weight="bold"),
                         text_color=CORES["roxo"]).pack(anchor="w", padx=22,
                                                        pady=(6, 2))

        rotulo("TEM PET?")
        self.escolha = ctk.CTkSegmentedButton(
            self, values=[TEM, NAO_TEM], height=32, corner_radius=8,
            fg_color=CORES["painel"], selected_color=CORES["roxo"],
            selected_hover_color="#a78bfa",
            unselected_color=CORES["painel"],
            unselected_hover_color="#3a3358", text_color=CORES["texto"],
            font=ctk.CTkFont(size=13, weight="bold"),
            command=lambda _v: self._mudou_algo())
        self.escolha.pack(anchor="w", padx=20)

        linha = ctk.CTkFrame(self, fg_color="transparent")
        linha.pack(fill="x", padx=20, pady=(8, 0))
        coluna_t = ctk.CTkFrame(linha, fg_color="transparent")
        coluna_t.pack(side="left")
        ctk.CTkLabel(coluna_t, text="TEMPORADA",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=CORES["roxo"]).pack(anchor="w", padx=2)
        self.menu_temporada = ctk.CTkOptionMenu(
            coluna_t, width=150, height=32, corner_radius=8,
            values=[SEM_TEMPORADA] + TEMPORADAS,
            fg_color=CORES["painel"], button_color=CORES["roxo"],
            button_hover_color="#a78bfa", dropdown_fg_color=CORES["painel"],
            dropdown_hover_color="#3a3358", text_color=CORES["texto"],
            font=ctk.CTkFont(size=13),
            command=lambda _v: self._mudou_algo())
        self.menu_temporada.pack(anchor="w")
        coluna_n = ctk.CTkFrame(linha, fg_color="transparent")
        coluna_n.pack(side="left", padx=(10, 0), fill="x", expand=True)
        ctk.CTkLabel(coluna_n, text="NOME DO PET",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=CORES["roxo"]).pack(anchor="w", padx=2)
        self.entrada_nome = ctk.CTkEntry(
            coluna_n, height=32, corner_radius=8, fg_color=CORES["painel"],
            border_color=CORES["painel_borda"], text_color=CORES["texto"],
            font=ctk.CTkFont(size=13), placeholder_text="Ex.: Bolinha")
        self.entrada_nome.pack(fill="x")
        self.entrada_nome.bind("<KeyRelease>", lambda e: self._agendar())
        self.entrada_nome.bind("<Return>", lambda e: self._mudou_algo())
        self.entrada_nome.bind("<FocusOut>", lambda e: self._mudou_algo())

        self.erro = ctk.CTkLabel(self, text="", height=18,
                                 font=ctk.CTkFont(size=12, weight="bold"),
                                 text_color=CORES["vermelho"])
        self.erro.pack(anchor="w", padx=22, pady=(6, 0))

        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", padx=20, pady=(8, 16), side="bottom")
        ctk.CTkButton(barra, text="Salvar e fechar", width=170, height=40,
                      corner_radius=10, fg_color=CORES["verde"],
                      hover_color="#16a34a", text_color="#08130d",
                      font=ctk.CTkFont(size=14, weight="bold"),
                      command=self.fechar).pack(side="right")
        ctk.CTkLabel(barra, text=f"Nome: até {NOME_PET_MAXIMO} letras",
                     font=ctk.CTkFont(size=11),
                     text_color=CORES["fraco"]).pack(side="left")

        self.mostrar(nome)
        self.after(80, self._focar)

    # ------------------------------------------------------------ dados --
    def _df(self):
        return self.app.dfs.get(ABA_GERAL)

    def _coluna(self, df, criar=False):
        """A coluna do pet no dataframe (cria vazia se o SQL nao rodou)."""
        alvo = coluna_banco(COLUNA_PET)
        for coluna in df.columns:
            if coluna_banco(coluna) == alvo:
                return coluna
        if not criar:
            return None
        coluna = ROTULOS_COLUNAS.get(alvo, COLUNA_PET)
        df[coluna] = ""
        return coluna

    def _mascara(self, df):
        return df["Nome"].astype(str) == str(self.nome)

    def _ler(self):
        df = self._df()
        if df is None or df.empty or "Nome" not in df.columns:
            return None, ""
        coluna = self._coluna(df)
        linhas = df.loc[self._mascara(df)]
        if coluna is None or linhas.empty:
            return None, ""
        return ler_pet(linhas.iloc[0][coluna])

    def _gravar(self, texto):
        df = self._df()
        if df is None or df.empty or "Nome" not in df.columns:
            return False
        coluna = self._coluna(df, criar=True)
        if df[coluna].dtype != object:
            df[coluna] = df[coluna].astype(object)
        mascara = self._mascara(df)
        atual = df.loc[mascara, coluna]
        if not atual.empty and str(atual.iloc[0] or "") == texto:
            return False                   # nada mudou
        df.loc[mascara, coluna] = texto
        return True

    def escolhido(self):
        """(tem, temporada, nome) dos campos."""
        tem = self.escolha.get() == TEM
        texto = self.menu_temporada.get()
        temporada = ("" if texto == SEM_TEMPORADA
                     else texto.replace("Temporada", "").strip())
        return tem, temporada, self.entrada_nome.get()

    # --------------------------------------------------------------- tela --
    def _ligar_campos(self, tem):
        estado = "normal" if tem else "disabled"
        self.menu_temporada.configure(state=estado)
        self.entrada_nome.configure(
            state=estado,
            text_color=CORES["texto"] if tem else CORES["fraco"])

    def pet_valido(self):
        """O pet escolhido pode ficar? (mostra o erro se nao)."""
        erro = validar_pet(*self.escolhido())
        self.erro.configure(text=erro or "")
        return erro is None

    def _agendar(self):
        """Digitando o nome: aplica um pouco depois de parar."""
        if self._agendado is not None:
            try:
                self.after_cancel(self._agendado)
            except tk.TclError:
                pass
        self._agendado = self.after(350, self._mudou_algo)

    def _mudou_algo(self):
        self._agendado = None
        tem, _temporada, _nome = self.escolhido()
        self._ligar_campos(tem)
        if not self.pet_valido():
            return                     # incompleto: espera o outro campo
        if not self._gravar(juntar_pet(*self.escolhido())):
            return
        self.mudou = True
        try:
            self.app._marcar_modificado()
            self.app._atualizar_card(self.nome)
        except Exception as erro:
            falha("[Pet] atualizar o card", erro)

    def mostrar(self, nome):
        """Troca o personagem mostrado (a janela continua aberta)."""
        self.nome = str(nome)
        self.titulo.configure(text=f"Pet  ·  {self.nome}")
        temporada, nome_pet = self._ler()
        tem = temporada is not None
        self.escolha.set(TEM if tem else NAO_TEM)
        self._ligar_campos(True)
        self.menu_temporada.set(rotulo_temporada(temporada) if tem
                                else SEM_TEMPORADA)
        self.entrada_nome.delete(0, "end")
        if nome_pet:
            self.entrada_nome.insert(0, nome_pet)
        self._ligar_campos(tem)
        self.erro.configure(text="")
        try:
            self.lift()
        except tk.TclError:
            pass                      # janela ja fechada

    def _nomes(self):
        """Os personagens na ordem dos cards da tela."""
        nomes = [str(c.dados.get("nome"))
                 for c in getattr(self.app, "cards_personagem", [])]
        return nomes or [self.nome]

    def _andar(self, passo):
        self._mudou_algo()
        if not self.pet_valido():
            return                     # pet incompleto: nao sai daqui
        nomes = self._nomes()
        indice = nomes.index(self.nome) if self.nome in nomes else -passo
        self.mostrar(nomes[(indice + passo) % len(nomes)])

    def _focar(self):
        try:
            self.lift()
            self.focus_force()
        except tk.TclError:
            pass                      # janela ja fechada

    def fechar(self):
        """Fecha; se algo mudou, salva no Supabase. Com o pet incompleto
        (tem, mas sem temporada ou sem nome) nao fecha."""
        if self._agendado is not None:
            try:
                self.after_cancel(self._agendado)
            except tk.TclError:
                pass
        self._mudou_algo()
        if not self.pet_valido():
            return
        mudou = self.mudou
        try:
            self.destroy()
        except tk.TclError:
            pass
        if mudou and getattr(self.app, "usar_supabase", False):
            self.app.salvar_supabase()
        elif mudou:
            self.app.status(f"{self.nome}: pet alterado.")

