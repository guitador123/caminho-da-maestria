# -*- coding: utf-8 -*-
"""
Janela de edicao de um personagem (Toplevel).

Aberta pelo botao `->` do card. Todos os campos do mockup sao editaveis aqui:

  - Identidade:  Titulo/Origem (dropdown), Poder
  - Progresso:   Torre das Ilusoes (0-30), Void Unificado, Void Apocalipse,
                  Núcleos Dimensionais, Fragmento do Vazio Disperso
  - Despertar:   Núcleos (dropdown), Epicos+ (dropdown)
  - Liberacao:   Núcleos (0-9), Epicos+ (0-4), estado (dropdown)
  - Equipamentos Void (12 checkboxes)
  - Acessorios (4 dropdowns) + Titulo/Origem
  - Dungeons semanais (7 checkboxes)

Ao salvar, os dataframes do app sao atualizados e o `salvar_supabase()` e
chamado (ele grava no Supabase).
"""

import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from janelas import centralizar_no_app

import caminhos

from opcoes import obter_opcoes
from dados_app import _num as _num_dados
from dados_app import (STATUS_PERSONAGEM, _decimal, formatar_decimal,
                       soma_no_milhar, ler_titulos, juntar_titulos,
                       titulos_do_jogo, COLUNA_PET, TEMPORADAS_PET,
                       juntar_pet, ler_pet, validar_pet)
from registro import falha

ABA_GERAL = "Geral"
ABA_PECAS = "Peças (Void)"
ABA_ACESSORIOS = "Acessórios Título"
ABA_SEMANAIS = "Semanais"

class _SeletorTitulos:
    """As caixas dos titulos respondem como um campo so: get() devolve o
    texto gravado no banco ("Origem do Caos | Renak")."""

    def __init__(self, caixas):
        self.caixas = caixas

    def get(self):
        return juntar_titulos(t for t, caixa in self.caixas if caixa.get())


class _SeletorPet:
    """Os campos do pet (20) respondem como um campo so: get() devolve o
    texto gravado no banco ('11|Bolinha' ou ''). Incompleto (tem, mas sem
    temporada ou nome): devolve o valor que ja estava (nao estraga nada)."""

    def __init__(self, escolha, menu, entrada, erro, original):
        self.escolha = escolha
        self.menu = menu
        self.entrada = entrada
        self.erro = erro
        self.original = original

    def escolhido(self):
        tem = self.escolha.get() == "Tem"
        texto = self.menu.get()
        temporada = ("" if texto == "–"
                     else texto.replace("Temporada", "").strip())
        return tem, temporada, self.entrada.get()

    def erro_atual(self):
        erro = validar_pet(*self.escolhido())
        try:
            self.erro.configure(text=erro or "")
        except tk.TclError:
            pass                      # janela ja fechada
        return erro

    def get(self):
        if self.erro_atual():
            return self.original
        return juntar_pet(*self.escolhido())


# rotulos dos status (15.1): a coluna e criada no dataframe se faltar
_ROTULOS_STATUS = {rotulo for _c, _b, rotulo, _t in STATUS_PERSONAGEM}
ROTULO_PET = "Pet de Recompensa"

# (coluna na tabela, rotulo, tipo)
CAMPOS_GERAIS = [
    ("Poder", "Ataque Total", "numero"),
    ("Torre Das Ilusões", "Torre das Ilusões (andar)", "torre"),
    ("Vazio Uni.", "Void Unificado", "numero"),
    ("Vazio Apo.", "Void Apocalipse", "numero"),
    ("Núcleos Dimensionais", "Núcleos Dimensionais", "numero"),
    ("Fragmento do Vazio Disperso", "Fragmento do Vazio Disperso", "numero"),
]

PECAS = [
    ("arma", "Arma"), ("luvas", "Luvas"), ("cota", "Cota"), ("botas", "Botas"),
    ("capa", "Capa"), ("calca", "Calça"), ("elmo", "Elmo"),
    ("escudos", "Escudo"), ("asas", "Asas"), ("facas", "Facas"),
    ("mascara", "Máscara"), ("diadema", "Diadema"),
]

ACESSORIOS = [
    ("anel", "Anel"), ("tornozeleira", "Tornozeleira"),
    ("brinco", "Brinco"), ("piercing", "Piercing"),
    ("colar", "Colar"),                  # 15.5
]

# as mesmas chaves NORMALIZADAS do card (card_personagem.DUNGEONS)
DUNGEONS = [
    ("void4", "Void 4"),
    ("altardarunha", "Altar da Ruína"),
    ("caminhoabissal", "Caminho Abissal"),
    ("fornalhainfernal", "Fornalha Infernal"),
    ("void123", "Void (1, 2 e 3)"),
    ("torredasilusoes", "Torre das Ilusões"),
    ("terradojulgamento", "Terra do Julgamento"),
]

# Opcoes dos dropdowns (regra do usuario, 14/11)
OPCOES_DESPERTAR_NUCLEOS = [f"{i} / 13" for i in range(14)]
OPCOES_DESPERTAR_EPICOS = [f"{i} / 9" for i in range(10)]
OPCOES_LIBERTACAO_NUCLEOS = [f"{i} / 9" for i in range(10)]
OPCOES_LIBERTACAO_EPICOS = [f"{i} / 4" for i in range(5)]

CORES = {
    "fundo": "#141221",
    "painel": "#1e1a30",
    "painel_borda": "#332d4d",
    "texto": "#f2f0fa",
    "suave": "#a49dc4",
    "roxo": "#8b5cf6",
    "verde": "#22c55e",
}


def _num(valor, padrao=0):
    """'5 / 9' -> 5; '618.002' (ponto de milhar) -> 618002."""
    if valor is None or valor == "":
        return padrao
    partes = str(valor).replace("/", " ").split()
    if not partes:
        return padrao
    return _num_dados(partes[0], padrao)


def _fracao_texto(valor, maximo):
    """'13/13' ou 13 -> '13 / 13' (formato dos dropdowns).

    Vazio continua vazio (nao inventa '0 / 13' para quem nao tem nada).
    """
    texto = str(valor if valor is not None else "").strip()
    if not texto:
        return ""
    try:
        numero = int(float(texto.split("/")[0]))
    except (TypeError, ValueError):
        return ""
    return f"{numero} / {maximo}"


def _verdadeiro(valor) -> bool:
    if isinstance(valor, bool):
        return valor
    if valor is None:
        return False
    return str(valor).strip().lower() in ("verdadeiro", "true", "1", "t", "sim")


class JanelaPersonagem(ctk.CTkToplevel):
    """Edicao de um personagem."""

    def __init__(self, app, nome):
        super().__init__(app)
        self.app = app
        self.nome = nome
        self.title(f"{nome} — Caminho da Maestria")
        caminhos.aplicar_icone(self)
        self.geometry("620x860")
        centralizar_no_app(self, app)   # no monitor do app (item 25)
        self.minsize(560, 700)
        self.configure(fg_color=CORES["fundo"])

        self._linhas = {}
        self._geral = self._linha_da_tabela(ABA_GERAL)
        self._pecas = self._linha_da_tabela(ABA_PECAS)
        self._acess = self._linha_da_tabela(ABA_ACESSORIOS)
        self._sem = self._linha_da_tabela(ABA_SEMANAIS)

        self._montar()
        self.after(60, self._focar)

    # ------------------------------------------------------------ dados ----
    def _coluna_no_df(self, df, chave):
        """Coluna real do dataframe para a chave logica (planilha ou banco)."""
        if df is None or df.empty:
            return None
        from opcoes import coluna_banco
        alvo = coluna_banco(chave)
        for coluna in df.columns:
            if coluna_banco(coluna) == alvo:
                return coluna
        return None

    def _coluna_semanal(self, chave):
        """Coluna da dungeon SEMANAL (a Torre tem outro nome no banco)."""
        df = self.app.dfs.get(ABA_SEMANAIS)
        coluna = self._coluna_no_df(df, chave)
        if coluna:
            return coluna
        from opcoes import mesmo_dado
        for coluna_df in (df.columns if df is not None else ()):
            if mesmo_dado(coluna_df, chave):
                return coluna_df
        return None

    def _valor(self, linha, chave, padrao=None):
        """Valor de um campo da linha do personagem.

        A linha tem as chaves NORMALIZADAS, entao "Arma" (planilha),
        "arma" (banco) e "ARMA" caem no mesmo lugar.
        """
        if not linha:
            return padrao
        from opcoes import coluna_banco
        if chave in linha:
            return linha[chave]
        return linha.get(coluna_banco(chave), padrao)

    def _linha_da_tabela(self, aba):
        """Linha do personagem na aba, com as chaves NORMALIZADAS.

        Sem isso a tela de edicao lia "arma" numa tabela que tem "Arma" e
        voltava vazia -> o que foi salvo nao aparecia marcado ao reabrir.
        """
        df = self.app.dfs.get(aba)
        if df is None or df.empty or "Nome" not in df.columns:
            return {}
        achada = df[df["Nome"].astype(str) == str(self.nome)]
        if achada.empty:
            return {}
        from opcoes import coluna_banco, chave_semanal
        linha = achada.iloc[0].to_dict()
        saida = {}
        for coluna, valor in linha.items():
            chave = coluna_banco(coluna)
            if aba == ABA_SEMANAIS:
                # a Torre semanal entra com a chave do app
                chave = chave_semanal(chave)
            saida[chave] = valor
        return saida

    # ------------------------------------------------------------- UI ------
    def _montar(self):
        topo = ctk.CTkFrame(self, fg_color="transparent")
        topo.pack(fill="x", padx=20, pady=(18, 6))
        ctk.CTkLabel(topo, text=self.nome, font=ctk.CTkFont(size=26, weight="bold"),
                     text_color=CORES["texto"]).pack(side="left")
        ctk.CTkLabel(topo, text="Editar personagem", font=ctk.CTkFont(size=14),
                     text_color=CORES["suave"]).pack(side="left", padx=12, pady=(10, 0))

        rolagem = ctk.CTkScrollableFrame(self, fg_color="transparent",
                                         scrollbar_button_color="#3a3358")
        rolagem.pack(fill="both", expand=True, padx=16, pady=(4, 8))

        self._secao(rolagem, "Identidade")
        self._campo_titulo(rolagem)
        self._campo_numero(rolagem, "Poder", "Ataque Total",
                           self._valor(self._geral, "Poder"))

        # status (15.1): Ataque, Ataque Especial e os 3 percentuais
        self._secao(rolagem, "Status")
        for _chave, coluna, rotulo, tipo in STATUS_PERSONAGEM:
            valor = self._valor(self._geral, coluna)
            if tipo == "percentual":
                self._campo_percentual(rolagem, rotulo, valor)
            else:
                self._campo_numero(rolagem, rotulo, rotulo, valor)
        linha = self._linha_campo(rolagem, "Soma (Ataque + Especial)")
        self._rotulo_soma = ctk.CTkLabel(
            linha, text="", font=ctk.CTkFont(size=15, weight="bold"),
            text_color=CORES["roxo"])
        self._rotulo_soma.pack(side="left")
        self._atualizar_soma()

        # pet do Sistema de Recompensa (20): o mesmo da edicao rapida
        self._secao(rolagem, "Pet de Recompensa")
        self._campo_pet(rolagem)

        self._secao(rolagem, "Progresso")
        for coluna, rotulo, tipo in CAMPOS_GERAIS[1:]:
            valor = self._valor(self._geral, coluna)
            if tipo == "torre":
                self._campo_torre(rolagem, coluna, rotulo, valor)
            else:
                self._campo_numero(rolagem, coluna, rotulo, valor)

        self._secao(rolagem, "Despertar")
        self._campo_combo(rolagem, "Núcleo", "Núcleos (Despertar)",
                           _fracao_texto(self._valor(self._geral, "Núcleo"), 13),
                           valores=list(OPCOES_DESPERTAR_NUCLEOS))
        self._campo_combo(rolagem, "Núcleos Épicos+", "Épicos+ (Despertar)",
                           _fracao_texto(self._valor(self._geral, "Núcleos Épicos+"), 9),
                           valores=list(OPCOES_DESPERTAR_EPICOS))

        self._secao(rolagem, "Libertação")
        # a liberacao tambem e dropdown (o banco guarda so o numero)
        self._campo_combo(rolagem, "Libertação Núcleos", "Núcleos (Libertação)",
                           _fracao_texto(self._valor(self._geral, "Libertação Núcleos"), 9),
                           valores=list(OPCOES_LIBERTACAO_NUCLEOS), fracao=True)
        self._campo_combo(rolagem, "Libertação Épicos+", "Épicos+ (Libertação)",
                           _fracao_texto(self._valor(self._geral, "Libertação Épicos+"), 4),
                           valores=list(OPCOES_LIBERTACAO_EPICOS), fracao=True)
        self._campo_combo(rolagem, "Libertação", "Estado da Libertação",
                           self._valor(self._geral, "Libertação"),
                           valores=["FALSO", "VERDADEIRO", "INEXISTENTE"])

        self._secao(rolagem, "Equipamentos Void")
        grade = ctk.CTkFrame(rolagem, fg_color="transparent")
        grade.pack(fill="x", padx=4)
        for indice, (chave, rotulo) in enumerate(PECAS):
            marcado = _verdadeiro(self._valor(self._pecas, chave))
            caixa = ctk.CTkCheckBox(grade, text=rotulo, font=ctk.CTkFont(size=13),
                                     text_color=CORES["suave"],
                                     fg_color=CORES["verde"],
                                     hover_color="#16a34a",
                                     border_color="#5b5378")
            if marcado:
                caixa.select()
            caixa.configure(command=self._propagar)
            caixa.grid(row=indice // 4, column=indice % 4, sticky="w",
                       padx=10, pady=4)
            real = self._coluna_no_df(self.app.dfs.get(ABA_PECAS), chave)
            self._linhas[("peca", real or chave)] = caixa
        # as 4 cartas de cada equipamento (15.3): a mesma edicao rapida do
        # card (clicar na linha da peca)
        ctk.CTkButton(rolagem, text="Cartas dos equipamentos  ›", width=220,
                      height=34, corner_radius=8, fg_color="#2a2440",
                      hover_color="#372f52", text_color=CORES["texto"],
                      font=ctk.CTkFont(size=13, weight="bold"),
                      command=lambda: self.app._abrir_cartas(self.nome, "arma")
                      ).pack(anchor="w", padx=14, pady=(8, 0))

        self._secao(rolagem, "Acessórios")
        for chave, rotulo in ACESSORIOS:
            self._campo_combo(rolagem, chave, rotulo,
                               self._valor(self._acess, chave),
                               aba=ABA_ACESSORIOS)

        self._secao(rolagem, "Dungeons semanais")
        grade2 = ctk.CTkFrame(rolagem, fg_color="transparent")
        grade2.pack(fill="x", padx=4)
        for indice, (chave, rotulo) in enumerate(DUNGEONS):
            marcado = _verdadeiro(self._valor(self._sem, chave))
            caixa = ctk.CTkCheckBox(grade2, text=rotulo, font=ctk.CTkFont(size=13),
                                     text_color=CORES["suave"],
                                     fg_color=CORES["verde"],
                                     hover_color="#16a34a",
                                     border_color="#5b5378")
            if marcado:
                caixa.select()
            caixa.configure(command=self._propagar)
            caixa.grid(row=indice // 4, column=indice % 4, sticky="w",
                       padx=10, pady=4)
            real = self._coluna_semanal(chave)
            self._linhas[("semanal", real or chave)] = caixa

        # --- botoes ---
        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", padx=20, pady=(4, 18))
        ctk.CTkButton(barra, text="Cancelar", width=140, height=42,
                      corner_radius=10, fg_color="#2a2440", hover_color="#372f52",
                      command=self.destroy).pack(side="right")
        ctk.CTkButton(barra, text="Salvar", width=160, height=42, corner_radius=10,
                      fg_color=CORES["verde"], hover_color="#16a34a",
                      text_color="#08130d",
                      font=ctk.CTkFont(size=15, weight="bold"),
                      command=self._salvar).pack(side="right", padx=(0, 12))

    def _secao(self, pai, titulo):
        ctk.CTkLabel(pai, text=titulo.upper(), font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=CORES["roxo"]).pack(anchor="w", padx=6, pady=(16, 6))

    def _linha_campo(self, pai, rotulo):
        linha = ctk.CTkFrame(pai, fg_color="transparent")
        linha.pack(fill="x", padx=6, pady=3)
        ctk.CTkLabel(linha, text=rotulo, width=190, anchor="w",
                     font=ctk.CTkFont(size=13), text_color=CORES["suave"]
                     ).pack(side="left")
        return linha

    def _campo_numero(self, pai, coluna, rotulo, valor, maximo=None):
        linha = self._linha_campo(pai, rotulo)
        entrada = ctk.CTkEntry(linha, width=130, height=34, corner_radius=8,
                                fg_color=CORES["painel"], border_color=CORES["painel_borda"],
                                text_color=CORES["texto"], font=ctk.CTkFont(size=14))
        entrada.insert(0, str(_num(valor)))
        entrada.pack(side="left")
        real = self._coluna_no_df(self.app.dfs.get(ABA_GERAL), coluna)
        self._linhas[("geral", real or coluna)] = (entrada, maximo)
        entrada.bind("<Return>", lambda e: self._propagar())
        entrada.bind("<FocusOut>", lambda e: self._propagar())
        return entrada

    def _campo_percentual(self, pai, rotulo, valor):
        """Campo de % com ate 2 casas decimais (aceita "35,25" e "35.25")."""
        linha = self._linha_campo(pai, rotulo)
        entrada = ctk.CTkEntry(linha, width=130, height=34, corner_radius=8,
                                fg_color=CORES["painel"], border_color=CORES["painel_borda"],
                                text_color=CORES["texto"], font=ctk.CTkFont(size=14))
        entrada.insert(0, formatar_decimal(valor))
        entrada.pack(side="left")
        real = self._coluna_no_df(self.app.dfs.get(ABA_GERAL), rotulo)
        self._linhas[("geral", real or rotulo)] = (entrada, "percentual")
        entrada.bind("<Return>", lambda e: self._propagar())
        entrada.bind("<FocusOut>", lambda e: self._propagar())
        return entrada

    def _atualizar_soma(self):
        """O "4.0" ao lado dos ataques (o mesmo do card)."""
        rotulo = getattr(self, "_rotulo_soma", None)
        if rotulo is None:
            return
        valores = {}
        for (tipo, coluna), item in self._linhas.items():
            if tipo == "geral" and isinstance(item, tuple):
                valores[self._coluna_banco(coluna)] = item[0].get()
        soma = soma_no_milhar(_num(valores.get("ataque")),
                              _num(valores.get("ataqueespecial")))
        try:
            rotulo.configure(text=soma)
        except tk.TclError:
            pass                      # janela ja fechada

    @staticmethod
    def _coluna_banco(coluna):
        from opcoes import coluna_banco
        return coluna_banco(coluna)

    def _campo_torre(self, pai, coluna, rotulo, valor):
        linha = self._linha_campo(pai, rotulo)
        entrada = ctk.CTkEntry(linha, width=90, height=34, corner_radius=8,
                                fg_color=CORES["painel"], border_color=CORES["painel_borda"],
                                text_color=CORES["texto"], font=ctk.CTkFont(size=14),
                                justify="center")
        entrada.insert(0, str(_num(valor)))
        entrada.pack(side="left")
        ctk.CTkLabel(linha, text="/ 30", font=ctk.CTkFont(size=13),
                     text_color=CORES["suave"]).pack(side="left", padx=6)
        real = self._coluna_no_df(self.app.dfs.get(ABA_GERAL), coluna)
        self._linhas[("geral", real or coluna)] = (entrada, 30)
        entrada.bind("<Return>", lambda e: self._propagar())
        entrada.bind("<FocusOut>", lambda e: self._propagar())
        return entrada

    def _campo_combo(self, pai, coluna, rotulo, valor, aba=None, valores=None,
                     fracao=False):
        linha = self._linha_campo(pai, rotulo)
        if valores is None:
            valores = obter_opcoes(aba or ABA_GERAL, coluna) or []
        if not valores:
            valores = [str(valor or "")]
        if valor and valor not in valores:
            valores = [str(valor)] + list(valores)
        combo = ctk.CTkComboBox(linha, width=300, height=34, corner_radius=8,
                                 fg_color=CORES["painel"],
                                 border_color=CORES["painel_borda"],
                                 button_color=CORES["roxo"],
                                 button_hover_color="#a78bfa",
                                 dropdown_fg_color=CORES["painel"],
                                 dropdown_text_color=CORES["texto"],
                                 dropdown_hover_color="#3a3358",
                                 text_color=CORES["texto"],
                                 font=ctk.CTkFont(size=13),
                                 values=list(valores))
        if valor:
            combo.set(str(valor))
        combo.pack(side="left")
        tabela = self.app.dfs.get(aba or ABA_GERAL)
        real = self._coluna_no_df(tabela, coluna)
        if fracao:
            # combo de fracao ("5 / 9"): o banco guarda so o numero
            self._linhas[("geral", real or coluna)] = (combo, "fracao")
        elif aba == ABA_ACESSORIOS:
            self._linhas[("acesso", real or coluna)] = combo
        else:
            self._linhas[("geral", real or coluna)] = combo
        combo.bind("<<ComboboxSelected>>", lambda e: self._propagar())
        return combo

    def _campo_pet(self, pai):
        """Tem / Nao tem, a temporada (1 a 11) e o nome do pet."""
        temporada, nome_pet = ler_pet(self._valor(self._geral, COLUNA_PET))
        tem = temporada is not None
        linha = self._linha_campo(pai, "Tem pet?")
        estilo = dict(height=34, corner_radius=8, text_color=CORES["texto"],
                      font=ctk.CTkFont(size=13))
        escolha = ctk.CTkSegmentedButton(
            linha, values=["Tem", "Não tem"], fg_color=CORES["painel"],
            selected_color=CORES["roxo"], selected_hover_color="#a78bfa",
            unselected_color=CORES["painel"],
            unselected_hover_color="#3a3358", **estilo)
        escolha.set("Tem" if tem else "Não tem")
        escolha.pack(side="left")
        linha = self._linha_campo(pai, "Temporada")
        menu = ctk.CTkOptionMenu(
            linha, width=170,
            values=["–"] + [f"Temporada {n}" for n in TEMPORADAS_PET],
            fg_color=CORES["painel"], button_color=CORES["roxo"],
            button_hover_color="#a78bfa", dropdown_fg_color=CORES["painel"],
            dropdown_hover_color="#3a3358", **estilo)
        menu.set(f"Temporada {temporada}" if tem else "–")
        menu.pack(side="left")
        linha = self._linha_campo(pai, "Nome do pet")
        entrada = ctk.CTkEntry(linha, width=220, fg_color=CORES["painel"],
                               border_color=CORES["painel_borda"],
                               placeholder_text="Ex.: Bolinha", **estilo)
        if nome_pet:
            entrada.insert(0, nome_pet)
        entrada.pack(side="left")
        erro = ctk.CTkLabel(pai, text="", height=18,
                            font=ctk.CTkFont(size=12, weight="bold"),
                            text_color="#f43f5e")
        erro.pack(anchor="w", padx=8)
        seletor = _SeletorPet(escolha, menu, entrada, erro,
                              self._valor(self._geral, COLUNA_PET) or "")

        def ligar(_v=None):
            estado = "normal" if escolha.get() == "Tem" else "disabled"
            menu.configure(state=estado)
            entrada.configure(state=estado)
            self._propagar()

        escolha.configure(command=ligar)
        menu.configure(command=lambda _v: self._propagar())
        entrada.bind("<Return>", lambda e: self._propagar())
        entrada.bind("<FocusOut>", lambda e: self._propagar())
        if not tem:
            menu.configure(state="disabled")
            entrada.configure(state="disabled")
        real = self._coluna_no_df(self.app.dfs.get(ABA_GERAL), COLUNA_PET)
        self._pet = seletor
        self._linhas[("geral", real or COLUNA_PET)] = seletor

    def _campo_titulo(self, pai):
        """Titulos (15.2): uma caixa por titulo do jogo, do mais forte ao
        mais fraco. O card mostra o mais forte e "+N" para os outros."""
        ctk.CTkLabel(pai, text="Títulos (o card mostra o mais forte)",
                     font=ctk.CTkFont(size=13), text_color=CORES["suave"]
                     ).pack(anchor="w", padx=6, pady=(2, 4))
        grade = ctk.CTkFrame(pai, fg_color="transparent")
        grade.pack(fill="x", padx=4)
        atuais = ler_titulos(self._valor(self._acess, "Título"))
        # um titulo fora da lista (versao antiga) continua aparecendo
        opcoes = titulos_do_jogo()
        opcoes += [t for t in atuais if t not in opcoes]
        caixas = []
        # em colunas, de cima para baixo: le-se do mais forte ao mais fraco
        por_coluna = (len(opcoes) + 1) // 2
        for indice, titulo in enumerate(opcoes):
            caixa = ctk.CTkCheckBox(grade, text=titulo, font=ctk.CTkFont(size=12),
                                     text_color=CORES["suave"],
                                     fg_color="#d4a72c", hover_color="#f5c451",
                                     border_color="#5b5378",
                                     command=self._propagar)
            if titulo in atuais:
                caixa.select()
            caixa.grid(row=indice % por_coluna, column=indice // por_coluna,
                       sticky="w", padx=10, pady=3)
            caixas.append((titulo, caixa))
        real = self._coluna_no_df(self.app.dfs.get(ABA_ACESSORIOS), "Título")
        self._linhas[("acesso", real or "Título")] = _SeletorTitulos(caixas)

    # ------------------------------------------------------------ salvar ----
    def _aplicar_ao_df(self):
        """Escreve os valores dos widgets nos dataframes do app."""
        df = self.app.dfs.get(ABA_GERAL)
        if df is not None and not df.empty and "Nome" in df.columns:
            mask = df["Nome"].astype(str) == str(self.nome)
            for coluna, item in self._linhas.items():
                if coluna[0] != "geral":
                    continue
                nome_coluna = coluna[1]
                if nome_coluna not in df.columns:
                    if isinstance(item, _SeletorPet):
                        # pet (20) que ainda nao veio do banco: coluna vazia
                        nome_coluna = ROTULO_PET
                        if nome_coluna not in df.columns:
                            df[nome_coluna] = ""
                    elif nome_coluna not in _ROTULOS_STATUS:
                        continue
                    # status novo (15.1) que ainda nao veio do banco
                    df[nome_coluna] = 0
                if isinstance(item, tuple):
                    entrada, maximo = item
                    valor = _num(entrada.get())
                    if maximo == "percentual":
                        valor = _decimal(entrada.get())
                        if df[nome_coluna].dtype.kind != "f":
                            # coluna so com zeros chega como inteiro:
                            # vira decimal antes de receber 35.25
                            df[nome_coluna] = [_decimal(v)
                                               for v in df[nome_coluna]]
                    elif maximo == "fracao":
                        # combo de fracao: a coluna e INTEIRA no banco,
                        # entao grava so o numero ("5 / 9" -> 5)
                        pass
                    else:
                        if maximo is not None:
                            valor = max(0, min(maximo, valor))
                        if nome_coluna == "Torre Das Ilusões":
                            valor = f"{valor} / 30"
                    df.loc[mask, nome_coluna] = valor
                else:
                    if (isinstance(item, _SeletorPet)
                            and df[nome_coluna].dtype != object):
                        df[nome_coluna] = df[nome_coluna].astype(object)
                    df.loc[mask, nome_coluna] = item.get()

        df = self.app.dfs.get(ABA_PECAS)
        if df is not None and not df.empty and "Nome" in df.columns:
            mask = df["Nome"].astype(str) == str(self.nome)
            for (tipo, chave), caixa in self._linhas.items():
                if tipo != "peca":
                    continue
                if chave in df.columns:
                    df.loc[mask, chave] = "VERDADEIRO" if caixa.get() else "FALSO"

        df = self.app.dfs.get(ABA_ACESSORIOS)
        if df is not None and not df.empty and "Nome" in df.columns:
            mask = df["Nome"].astype(str) == str(self.nome)
            for (tipo, chave), combo in self._linhas.items():
                if tipo != "acesso":
                    continue
                if chave in df.columns:
                    df.loc[mask, chave] = combo.get()

        df = self.app.dfs.get(ABA_SEMANAIS)
        if df is not None and not df.empty and "Nome" in df.columns:
            mask = df["Nome"].astype(str) == str(self.nome)
            for (tipo, chave), caixa in self._linhas.items():
                if tipo != "semanal":
                    continue
                if chave in df.columns:
                    df.loc[mask, chave] = "Verdadeiro" if caixa.get() else "Falso"

    def _propagar(self):
        """Envia as alteracoes para o app: o card atualiza na hora."""
        try:
            self._aplicar_ao_df()
            self._atualizar_soma()
            self.app._marcar_modificado()
            self.app._atualizar_card(self.nome)
            # os contadores do "Caminho da Maestria" (despertar completo,
            # liberacao completa, torre, etc.) tambem mudam ao vivo
            self.app._atualizar_cards()
            self.app.status(f"{self.nome}: alteracoes aplicadas (clique em Salvar "
                            f"para gravar no Supabase).")
        except Exception as erro:
            self.app.status(f"Erro ao aplicar a alteracao: {erro}")

    def _salvar(self):
        """Grava nos dataframes e pede o salvamento no Supabase."""
        pet = getattr(self, "_pet", None)
        if pet is not None and pet.erro_atual():
            # tem pet, mas falta a temporada ou o nome: nao fecha
            return
        try:
            self._aplicar_ao_df()
            self.app._marcar_modificado()
            self.app._atualizar_cards()
            self.app._atualizar_card(self.nome)
            self.destroy()
            if self.app.usar_supabase:
                self.app.salvar_supabase()
            else:
                self.app.status(f"{self.nome}: alteracoes aplicadas.")
        except Exception as erro:
            messagebox.showerror("Erro ao salvar", str(erro))

    def _focar(self):
        try:
            self.lift()
            self.focus_force()
        except tk.TclError:
            pass                      # janela ja fechada
        except Exception:
            falha("focar a janela do personagem")
