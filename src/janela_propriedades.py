# -*- coding: utf-8 -*-
"""
Edicao rapida das PROPRIEDADES de uma peca do Void (item 23).

Abre ao clicar na linha de uma peca no card, com o painel "Equipamentos
Void" na vista Propriedades. As setas passam para a peca anterior/seguinte
(os 7 equipamentos e os 5 acessorios) sem fechar.

Cada peca tem 5 slots: a propriedade (lista das 15, as 6 recomendadas
primeiro, marcadas com "●") e o valor. A raridade sai do valor sozinha.
Um slot incompleto (propriedade sem valor, valor fora do intervalo...)
mostra o erro e nao deixa trocar de peca nem fechar. Os avisos (amarelos)
nao impedem nada: Recuperacao de MP/AP (sempre), propriedade nao
recomendada e propriedade repetida.

Cada mudanca valida vale na hora (o card atualiza). Fechar (botao ou X)
salva no Supabase se algo mudou.
"""

import tkinter as tk

import customtkinter as ctk

from janelas import centralizar_no_app

import caminhos
from card_personagem import CORES_RARIDADE, PECAS_VOID
from config_app import ABA_PECAS, ROTULOS_COLUNAS
from dados_app import (NOMES_RARIDADES,
                       PECAS_COM_PROPRIEDADES, PROPRIEDADES_VOID,
                       SLOTS_PROPRIEDADES, avisos_propriedades,
                       coluna_propriedades, formatar_propriedade,
                       intervalo_propriedade, juntar_propriedades,
                       ler_propriedades, raridade_da_propriedade,
                       recomendadas_na_peca, validar_propriedade)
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
    "aviso": "#f5c451",
}

VAZIO = "(vazio)"
MARCA_RECOMENDADA = "● "        # "● Ataque" na lista
NOMES_PECAS = dict(PECAS_VOID)
# o texto da lista -> a chave da propriedade
OPCOES = {}
for _chave, _nome, *_resto, _recomendada in PROPRIEDADES_VOID:
    OPCOES[(MARCA_RECOMENDADA if _recomendada else "") + _nome] = _chave
TEXTO_DA_CHAVE = {chave: texto for texto, chave in OPCOES.items()}
ESPERA_DIGITACAO = 350               # ms sem digitar para valer no card


class JanelaPropriedades(ctk.CTkToplevel):
    """As 5 propriedades de uma peca do Void de um personagem."""

    def __init__(self, app, nome, peca):
        super().__init__(app)
        self.app = app
        self.nome = None
        self.peca = None
        self.mudou = False
        self._job = None
        self.title("Propriedades do Void")
        caminhos.aplicar_icone(self)
        self.geometry("520x500")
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
        self.botao_anterior = ctk.CTkButton(
            topo, text="‹", command=lambda: self._andar(-1),
            **estilo_seta)
        self.botao_anterior.pack(side="left")
        self.titulo = ctk.CTkLabel(topo, text="",
                                   font=ctk.CTkFont(size=18, weight="bold"),
                                   text_color=CORES["texto"])
        self.titulo.pack(side="left", padx=12)
        self.botao_seguinte = ctk.CTkButton(
            topo, text="›", command=lambda: self._andar(1),
            **estilo_seta)
        self.botao_seguinte.pack(side="right")

        self.subtitulo = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=12),
                                      text_color=CORES["suave"])
        self.subtitulo.pack(anchor="w", padx=22, pady=(0, 8))

        self.slots = []
        corpo = ctk.CTkFrame(self, fg_color="transparent")
        corpo.pack(fill="x", padx=20)
        for indice in range(SLOTS_PROPRIEDADES):
            linha = ctk.CTkFrame(corpo, fg_color="transparent")
            linha.pack(fill="x", pady=4)
            marca = ctk.CTkLabel(linha, text="", width=14, height=14,
                                 corner_radius=3, fg_color=CORES["painel"])
            marca.pack(side="left", padx=(2, 8))
            ctk.CTkLabel(linha, text=f"{indice + 1}", width=14,
                         font=ctk.CTkFont(size=13, weight="bold"),
                         text_color=CORES["suave"]).pack(side="left")
            menu = ctk.CTkOptionMenu(
                linha, width=236, height=32, corner_radius=8,
                fg_color=CORES["painel"], button_color=CORES["roxo"],
                button_hover_color="#a78bfa",
                dropdown_fg_color=CORES["painel"],
                dropdown_hover_color="#3a3358",
                text_color=CORES["texto"], font=ctk.CTkFont(size=13),
                values=[VAZIO] + list(OPCOES),
                command=lambda _v, i=indice: self._escolher(i))
            menu.pack(side="left", padx=(6, 6))
            valor = ctk.CTkEntry(
                linha, width=92, height=32, corner_radius=8,
                fg_color=CORES["painel"], border_color=CORES["painel_borda"],
                text_color=CORES["texto"], font=ctk.CTkFont(size=13))
            valor.pack(side="left")
            valor.bind("<KeyRelease>", lambda e: self._digitou())
            valor.bind("<Return>", lambda e: self._aplicar())
            valor.bind("<FocusOut>", lambda e: self._aplicar())
            raridade = ctk.CTkLabel(linha, text="", width=80, anchor="w",
                                    font=ctk.CTkFont(size=12, weight="bold"),
                                    text_color=CORES["fraco"])
            raridade.pack(side="left", padx=(8, 0))
            self.slots.append((marca, menu, valor, raridade))

        self.erro = ctk.CTkLabel(self, text="", height=18, anchor="w",
                                 justify="left", wraplength=470,
                                 font=ctk.CTkFont(size=12, weight="bold"),
                                 text_color=CORES["vermelho"])
        self.erro.pack(fill="x", padx=22, pady=(8, 0))
        self.avisos = ctk.CTkLabel(self, text="", anchor="w", justify="left",
                                   wraplength=470, font=ctk.CTkFont(size=12),
                                   text_color=CORES["aviso"])
        self.avisos.pack(fill="x", padx=22, pady=(2, 0))

        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(side="bottom", fill="x", padx=20, pady=(8, 16))
        ctk.CTkButton(barra, text="Salvar e fechar", width=170, height=40,
                      corner_radius=10, fg_color=CORES["verde"],
                      hover_color="#16a34a", text_color="#08130d",
                      font=ctk.CTkFont(size=14, weight="bold"),
                      command=self.fechar).pack(side="right")
        ctk.CTkLabel(barra, text="● = recomendada · a raridade sai "
                                 "do valor sozinha",
                     font=ctk.CTkFont(size=11),
                     text_color=CORES["fraco"]).pack(side="left")

        self.mostrar(nome, peca)
        self.after(80, self._focar)

    # ------------------------------------------------------------ dados --
    def _df(self):
        return self.app.dfs.get(ABA_PECAS)

    def _coluna(self, df, criar=False):
        """A coluna das propriedades da peca no dataframe (cria se faltar)."""
        alvo = coluna_banco(coluna_propriedades(self.peca))
        for coluna in df.columns:
            if coluna_banco(coluna) == alvo:
                return coluna
        if not criar:
            return None
        # a coluna ainda nao veio do banco (o SQL nao rodou): cria vazia
        coluna = ROTULOS_COLUNAS.get(alvo, coluna_propriedades(self.peca))
        df[coluna] = ""
        return coluna

    def _mascara(self, df):
        return df["Nome"].astype(str) == str(self.nome)

    def _ler(self):
        df = self._df()
        if df is None or df.empty or "Nome" not in df.columns:
            return ""
        coluna = self._coluna(df)
        linhas = df.loc[self._mascara(df)]
        if coluna is None or linhas.empty:
            return ""
        valor = linhas.iloc[0][coluna]
        return valor if isinstance(valor, str) else ""

    def _gravar(self, texto):
        df = self._df()
        if df is None or df.empty or "Nome" not in df.columns:
            return
        coluna = self._coluna(df, criar=True)
        if df[coluna].dtype != object:
            df[coluna] = df[coluna].astype(object)
        df.loc[self._mascara(df), coluna] = texto

    # ------------------------------------------------------------ slots --
    def _escolhidos(self):
        """[(chave ou '', texto do valor)] dos 5 slots."""
        saida = []
        for _marca, menu, valor, _raridade in self.slots:
            chave = OPCOES.get(menu.get(), "")
            saida.append((chave, valor.get()))
        return saida

    def _validar(self):
        """(slots prontos para gravar, 1o erro ou None) e pinta cada slot
        (o quadradinho e a raridade, as cores do card)."""
        prontos, primeiro_erro = [], None
        for (marca, _menu, campo, rotulo), (chave, texto) in zip(
                self.slots, self._escolhidos()):
            valor, erro = validar_propriedade(chave, texto, self.peca)
            raridade = (raridade_da_propriedade(chave, valor, self.peca)
                        if erro is None and valor is not None else None)
            cor = CORES_RARIDADE.get(raridade)
            marca.configure(fg_color=cor or CORES["painel"])
            rotulo.configure(text=NOMES_RARIDADES.get(raridade, ""),
                             text_color=cor or CORES["fraco"])
            campo.configure(border_color=CORES["vermelho"] if erro
                            else CORES["painel_borda"])
            faixa = intervalo_propriedade(chave, self.peca) if chave else None
            campo.configure(placeholder_text=(
                f"{formatar_propriedade(chave, faixa[0])} ~ "
                f"{formatar_propriedade(chave, faixa[1])}" if faixa else ""))
            if erro and primeiro_erro is None:
                primeiro_erro = erro
            prontos.append((chave, valor) if valor is not None else None)
        return prontos, primeiro_erro

    def slots_validos(self):
        """Os 5 slots podem ficar? (mostra o erro e os avisos)."""
        prontos, erro = self._validar()
        self.erro.configure(text=erro or "")
        self.avisos.configure(text="\n".join(
            "⚠ " + aviso for aviso in
            avisos_propriedades([c for c, _t in self._escolhidos()])))
        self._pintar_subtitulo(prontos)
        return erro is None

    def _pintar_subtitulo(self, prontos):
        posicao = PECAS_COM_PROPRIEDADES.index(self.peca) + 1
        self.subtitulo.configure(
            text=f"Peça {posicao} de {len(PECAS_COM_PROPRIEDADES)}  ·  "
                 f"{recomendadas_na_peca(prontos)} de 5 recomendadas  ·  "
                 "as setas trocam de peça")

    def _viva(self):
        try:
            return bool(self.winfo_exists())
        except tk.TclError:
            return False

    def _aplicar(self):
        """Grava no dataframe e atualiza o card (se tudo estiver valido)."""
        if not self._viva():
            return                    # o FocusOut chega depois de fechar
        if self._job is not None:
            try:
                self.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None
        if not self.slots_validos():
            return
        prontos, _erro = self._validar()
        texto = juntar_propriedades(prontos)
        if texto == self._ler():
            return
        self._gravar(texto)
        self.mudou = True
        try:
            self.app._marcar_modificado()
            self.app._atualizar_card(self.nome)
        except Exception as erro:
            falha("[Propriedades] atualizar o card", erro)

    def _digitou(self):
        """Digitando: valida na hora e so vale no card quando parar."""
        if not self._viva():
            return
        self.slots_validos()
        if self._job is not None:
            try:
                self.after_cancel(self._job)
            except tk.TclError:
                pass
        self._job = self.after(ESPERA_DIGITACAO, self._aplicar)

    def _escolher(self, indice):
        _marca, menu, campo, _rotulo = self.slots[indice]
        if menu.get() == VAZIO:
            campo.delete(0, "end")        # tirou a propriedade: e o valor
        self._aplicar()
        if menu.get() != VAZIO and not campo.get().strip():
            campo.focus_set()

    # --------------------------------------------------------------- tela --
    def mostrar(self, nome, peca):
        """Troca o personagem/peca mostrados (a janela continua aberta)."""
        self.nome = str(nome)
        self.peca = (peca if peca in PECAS_COM_PROPRIEDADES
                     else PECAS_COM_PROPRIEDADES[0])
        self.titulo.configure(
            text=f"{self.nome}  ·  {NOMES_PECAS.get(self.peca, self.peca)}")
        for (_marca, menu, campo, _rotulo), slot in zip(
                self.slots, ler_propriedades(self._ler(), self.peca)):
            campo.delete(0, "end")
            if slot is None:
                menu.set(VAZIO)
            else:
                chave, valor = slot
                menu.set(TEXTO_DA_CHAVE[chave])
                campo.insert(0, formatar_propriedade(chave, valor)
                             .replace("%", ""))
        self.slots_validos()
        try:
            self.lift()
        except tk.TclError:
            pass                      # janela ja fechada

    def _andar(self, passo):
        self._aplicar()
        if not self.slots_validos():
            return                     # slot incompleto: nao sai da peca
        indice = PECAS_COM_PROPRIEDADES.index(self.peca)
        self.mostrar(self.nome, PECAS_COM_PROPRIEDADES[
            (indice + passo) % len(PECAS_COM_PROPRIEDADES)])

    def _focar(self):
        try:
            self.lift()
            self.focus_force()
        except tk.TclError:
            pass                      # janela ja fechada

    def fechar(self):
        """Fecha; se algo mudou, salva no Supabase. Com um slot incompleto
        nao fecha (complete, ou volte a propriedade para "(vazio)")."""
        self._aplicar()
        if not self.slots_validos():
            return
        mudou = self.mudou
        try:
            self.destroy()
        except tk.TclError:
            pass
        if mudou and getattr(self.app, "usar_supabase", False):
            self.app.salvar_supabase()
        elif mudou:
            self.app.status(f"{self.nome}: propriedades alteradas.")
