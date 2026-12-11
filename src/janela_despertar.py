# -*- coding: utf-8 -*-
"""
Edicao rapida do Despertar e da Libertacao (opcao A, 11/12).

Abre ao clicar nos blocos DESPERTAR / LIBERTACAO do card. Cada contador
tem - e +; o Estado da Libertacao e um botao de 3 opcoes; "Completar tudo"
poe tudo no maximo. As setas passam para o personagem anterior/seguinte
sem fechar.

Cada clique vale na hora (o card atualiza). Fechar (botao, X ou Esc)
salva no Supabase se algo mudou.

Formato no banco (o mesmo da janela do personagem):
  Despertar  -> texto "13 / 13" (colunas nucleo e nucleos_epicos)
  Libertacao -> so o numero (libertacao_nucleos, libertacao_epicos)
  Estado     -> "VERDADEIRO" / "FALSO" / "INEXISTENTE" (libertacao)
"""

import tkinter as tk

import customtkinter as ctk

from janelas import centralizar_no_app

import caminhos
from config_app import ABA_GERAL
from dados_app import _coluna_no_df
from registro import falha

CORES = {
    "fundo": "#141221",
    "painel": "#1e1a30",
    "botao": "#2a2440",
    "botao_hover": "#372f52",
    "texto": "#f2f0fa",
    "suave": "#a49dc4",
    "fraco": "#6f688f",
    "roxo": "#8b5cf6",
    "verde": "#22c55e",
}

# (chave no banco, secao, rotulo, maximo, guarda como "n / max")
CONTADORES = [
    ("nucleo", "DESPERTAR", "Núcleos", 13, True),
    ("nucleos_epicos", "DESPERTAR", "Épicos+", 9, True),
    ("libertacao_nucleos", "LIBERTAÇÃO", "Núcleos", 9, False),
    ("libertacao_epicos", "LIBERTAÇÃO", "Épicos+", 4, False),
]
ESTADOS = ["FALSO", "VERDADEIRO", "INEXISTENTE"]
COLUNA_ESTADO = "libertacao"


def ler_contador(valor):
    """'13 / 13', '7', 7.0, '' ou None -> o numero (0 se vazio)."""
    texto = str(valor if valor is not None else "").strip()
    if not texto or texto.lower() == "nan":
        return 0
    try:
        return max(0, int(float(texto.split("/")[0])))
    except (TypeError, ValueError):
        return 0


def valor_do_contador(numero, maximo, como_fracao):
    """O que vai para a tabela: '7 / 13' (Despertar) ou 7 (Libertacao)."""
    numero = max(0, min(maximo, int(numero)))
    return f"{numero} / {maximo}" if como_fracao else numero


class JanelaDespertar(ctk.CTkToplevel):
    """Despertar e Libertacao de um personagem, com - / +."""

    def __init__(self, app, nome):
        super().__init__(app)
        self.app = app
        self.nome = None
        self.mudou = False
        self.title("Despertar e Libertação")
        caminhos.aplicar_icone(self)
        self.geometry("440x470")
        self.resizable(False, False)
        self.configure(fg_color=CORES["fundo"])
        self.transient(app)
        centralizar_no_app(self, app)   # no monitor do app (item 25)
        self.protocol("WM_DELETE_WINDOW", self.fechar)
        self.bind("<Escape>", lambda e: self.fechar())

        topo = ctk.CTkFrame(self, fg_color="transparent")
        topo.pack(fill="x", padx=20, pady=(16, 2))
        estilo_seta = dict(width=36, height=32, corner_radius=8,
                           fg_color=CORES["botao"], hover_color=CORES["botao_hover"],
                           font=ctk.CTkFont(size=18, weight="bold"))
        ctk.CTkButton(topo, text="‹", command=lambda: self._andar(-1),
                      **estilo_seta).pack(side="left")
        self.titulo = ctk.CTkLabel(topo, text="",
                                   font=ctk.CTkFont(size=17, weight="bold"),
                                   text_color=CORES["texto"])
        self.titulo.pack(side="left", padx=12)
        ctk.CTkButton(topo, text="›", command=lambda: self._andar(1),
                      **estilo_seta).pack(side="right")
        ctk.CTkLabel(self, text="As setas trocam de personagem",
                     font=ctk.CTkFont(size=12), text_color=CORES["suave"]
                     ).pack(anchor="w", padx=22, pady=(0, 4))

        self.valores = {}               # chave -> CTkLabel com "7 / 9"
        secao_atual = None
        for chave, secao, rotulo, maximo, _fracao in CONTADORES:
            if secao != secao_atual:
                self._rotulo_secao(secao)
                secao_atual = secao
            self._linha_contador(chave, rotulo, maximo)

        linha = ctk.CTkFrame(self, fg_color="transparent")
        linha.pack(fill="x", padx=22, pady=(8, 0))
        ctk.CTkLabel(linha, text="Estado", font=ctk.CTkFont(size=14),
                     text_color=CORES["suave"]).pack(side="left")
        self.estado = ctk.CTkSegmentedButton(
            linha, values=ESTADOS, height=30, corner_radius=8,
            fg_color=CORES["painel"], selected_color=CORES["roxo"],
            selected_hover_color="#a78bfa", unselected_color=CORES["painel"],
            unselected_hover_color="#3a3358", text_color=CORES["texto"],
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._escolher_estado)
        self.estado.pack(side="right")

        ctk.CTkButton(self, text="Completar tudo", width=160, height=34,
                      corner_radius=8, fg_color="#1f7a4d", hover_color="#16a34a",
                      text_color="#ffffff", font=ctk.CTkFont(size=13, weight="bold"),
                      command=self.completar_tudo).pack(anchor="w", padx=22,
                                                        pady=(14, 0))

        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", padx=20, pady=(8, 16), side="bottom")
        ctk.CTkButton(barra, text="Salvar e fechar", width=170, height=40,
                      corner_radius=10, fg_color=CORES["verde"],
                      hover_color="#16a34a", text_color="#08130d",
                      font=ctk.CTkFont(size=14, weight="bold"),
                      command=self.fechar).pack(side="right")
        ctk.CTkLabel(barra, text="Vale na hora no card",
                     font=ctk.CTkFont(size=11),
                     text_color=CORES["fraco"]).pack(side="left")

        self.mostrar(nome)
        self.after(80, self._focar)

    # --------------------------------------------------------------- tela --
    def _rotulo_secao(self, texto):
        ctk.CTkLabel(self, text=texto, font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=CORES["roxo"]).pack(anchor="w", padx=22,
                                                    pady=(10, 2))

    def _linha_contador(self, chave, rotulo, maximo):
        linha = ctk.CTkFrame(self, fg_color="transparent")
        linha.pack(fill="x", padx=22, pady=3)
        ctk.CTkLabel(linha, text=rotulo, font=ctk.CTkFont(size=14),
                     text_color=CORES["suave"]).pack(side="left")
        estilo = dict(width=34, height=30, corner_radius=8,
                      fg_color=CORES["botao"], hover_color=CORES["botao_hover"],
                      text_color=CORES["texto"],
                      font=ctk.CTkFont(size=16, weight="bold"))
        ctk.CTkButton(linha, text="+", command=lambda: self.somar(chave, 1),
                      **estilo).pack(side="right")
        valor = ctk.CTkLabel(linha, text="", width=86,
                             font=ctk.CTkFont(size=16, weight="bold"),
                             text_color=CORES["texto"])
        valor.pack(side="right", padx=6)
        ctk.CTkButton(linha, text="−", command=lambda: self.somar(chave, -1),
                      **estilo).pack(side="right")
        self.valores[chave] = valor

    # ------------------------------------------------------------ dados --
    def _df(self):
        return self.app.dfs.get(ABA_GERAL)

    def _mascara(self, df):
        coluna_nome = _coluna_no_df(df, "character_name") or "Nome"
        return df[coluna_nome].astype(str) == str(self.nome)

    def _ler(self, chave):
        df = self._df()
        if df is None or df.empty:
            return None
        coluna = _coluna_no_df(df, chave)
        if coluna is None:
            return None
        linhas = df.loc[self._mascara(df), coluna]
        return None if linhas.empty else linhas.iloc[0]

    def _gravar(self, chave, valor):
        """Grava no dataframe; devolve True se mudou."""
        df = self._df()
        if df is None or df.empty:
            return False
        coluna = _coluna_no_df(df, chave)
        if coluna is None:
            return False
        mascara = self._mascara(df)
        atual = df.loc[mascara, coluna]
        if atual.empty or str(atual.iloc[0]) == str(valor):
            return False
        if isinstance(valor, str) and df[coluna].dtype != object:
            df[coluna] = df[coluna].astype(object)
        df.loc[mascara, coluna] = valor
        return True

    def contador(self, chave):
        return ler_contador(self._ler(chave))

    def _aplicou(self, mudou):
        """Depois de gravar: marca a conta e redesenha o card."""
        self._atualizar_tela()
        if not mudou:
            return
        self.mudou = True
        try:
            self.app._marcar_modificado()
            self.app._atualizar_card(self.nome)
        except Exception as erro:
            falha("[Despertar] atualizar o card", erro)

    # ------------------------------------------------------------ acoes --
    def somar(self, chave, passo):
        _c, _s, _r, maximo, fracao = next(c for c in CONTADORES if c[0] == chave)
        novo = max(0, min(maximo, self.contador(chave) + passo))
        self._aplicou(self._gravar(chave, valor_do_contador(novo, maximo, fracao)))

    def _escolher_estado(self, estado):
        self._aplicou(self._gravar(COLUNA_ESTADO, estado))

    def completar_tudo(self):
        """Tudo no maximo; o Estado vira VERDADEIRO (se o personagem tem
        Libertacao: INEXISTENTE continua INEXISTENTE)."""
        mudou = False
        for chave, _s, _r, maximo, fracao in CONTADORES:
            mudou |= self._gravar(chave, valor_do_contador(maximo, maximo, fracao))
        if str(self._ler(COLUNA_ESTADO) or "").upper() != "INEXISTENTE":
            mudou |= self._gravar(COLUNA_ESTADO, "VERDADEIRO")
        self._aplicou(mudou)

    def _atualizar_tela(self):
        for chave, _s, _r, maximo, _f in CONTADORES:
            self.valores[chave].configure(text=f"{self.contador(chave)} / {maximo}")
        estado = str(self._ler(COLUNA_ESTADO) or "").upper()
        self.estado.set(estado if estado in ESTADOS else "")

    def mostrar(self, nome):
        """Troca o personagem mostrado (a janela continua aberta)."""
        self.nome = str(nome)
        self.titulo.configure(text=f"{self.nome}  ·  Despertar e Libertação")
        self._atualizar_tela()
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
        """Fecha; se algo mudou, salva no Supabase."""
        mudou = self.mudou
        try:
            self.destroy()
        except tk.TclError:
            pass
        if mudou and getattr(self.app, "usar_supabase", False):
            self.app.salvar_supabase()
        elif mudou:
            self.app.status(f"{self.nome}: Despertar/Libertação alterados.")
