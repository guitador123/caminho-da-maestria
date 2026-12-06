"""Propriedades das pecas do Void (23): lista, intervalos, raridade,
gravacao, avisos e o card."""

import pytest

import supabase_db as db
from card_personagem import CORES_RARIDADE, PECAS_VOID
from config_app import ROTULOS_COLUNAS
from dados_app import (AVISO_MP, PECAS_COM_PROPRIEDADES, PROPRIEDADES_VOID,
                       RARIDADES, RECOMENDADAS, SLOTS_PROPRIEDADES,
                       avisos_propriedades, coluna_propriedades,
                       formatar_propriedade, intervalo_propriedade,
                       juntar_propriedades, ler_propriedades,
                       raridade_da_propriedade, recomendadas_na_peca,
                       validar_propriedade)
from opcoes import coluna_banco


def test_15_propriedades_e_as_6_recomendadas_primeiro():
    assert len(PROPRIEDADES_VOID) == 15
    assert RECOMENDADAS == ["ataque", "mp", "ataque_especial", "critico",
                            "dano_critico", "costas"]
    assert [p[0] for p in PROPRIEDADES_VOID[:6]] == RECOMENDADAS
    assert len({p[0] for p in PROPRIEDADES_VOID}) == 15


def test_as_12_pecas_do_card_tem_propriedades():
    assert PECAS_COM_PROPRIEDADES == [chave for chave, _ in PECAS_VOID]


@pytest.mark.parametrize("chave, peca, faixa", [
    ("ataque", "arma", (361, 560)),
    ("ataque", "asas", (361, 560)),              # o resto e igual
    ("costas", "arma", (1.02, 5.00)),
    ("costas", "diadema", (0.51, 2.50)),         # so nos acessorios
    ("dano_lanca", "elmo", (15, 3000)),
    ("nada", "arma", None),
])
def test_intervalos(chave, peca, faixa):
    assert intervalo_propriedade(chave, peca) == faixa


@pytest.mark.parametrize("valor, raridade", [
    (361, "comum"), (410.74, "comum"),
    (410.75, "raro"),                            # 25% cravado: a de cima
    (460.5, "raro"),                             # era Epico com 50%
    (490.34, "raro"), (490.35, "epico"),         # 65%
    (530.14, "epico"), (530.15, "lendario"),     # 85%
    (540.1, "lendario"),                         # era Ancestral com 90%
    (550.04, "lendario"), (550.05, "ancestral"), # 95%: os 5% mais altos
    (560, "ancestral"),
])
def test_raridade_do_ataque_pela_posicao_no_intervalo(valor, raridade):
    assert raridade_da_propriedade("ataque", valor, "arma") == raridade


@pytest.mark.parametrize("chave, valor, raridade", [
    # o caso do jogo (06/12): Ataque Especial 978 e Lendario
    ("ataque_especial", 978, "lendario"),
    ("ataque_especial", 980, "lendario"),
    ("ataque_especial", 981, "ancestral"),       # as 20 melhores: 981-1000
    ("dano_critico", 31.20, "lendario"),
    ("dano_critico", 31.21, "ancestral"),
])
def test_ancestral_sao_os_5_por_cento_mais_altos(chave, valor, raridade):
    assert raridade_da_propriedade(chave, valor, "arma") == raridade


def test_raridade_nos_acessorios_usa_o_intervalo_deles():
    assert raridade_da_propriedade("costas", 2.5, "asas") == "ancestral"
    assert raridade_da_propriedade("costas", 2.5, "arma") == "raro"


def test_todas_as_raridades_tem_cor():
    assert {r[0] for r in RARIDADES} == set(CORES_RARIDADE)


@pytest.mark.parametrize("chave, texto, peca, esperado", [
    ("dano_critico", "29,40%", "arma", (29.4, None)),
    ("dano_critico", "29.4", "arma", (29.4, None)),
    ("dano_lanca", "1.000", "arma", (1000, None)),        # milhar
    ("ataque", "470", "arma", (470, None)),
    ("", "", "arma", (None, None)),                       # slot vazio
])
def test_validar_aceita(chave, texto, peca, esperado):
    assert validar_propriedade(chave, texto, peca) == esperado


@pytest.mark.parametrize("chave, texto, peca, trecho", [
    ("ataque", "", "arma", "Digite o valor"),
    ("", "470", "arma", "Escolha a propriedade"),
    ("ataque", "abc", "arma", "número"),
    ("ataque", "470,5", "arma", "inteiro"),
    ("ataque", "600", "arma", "vai de 361 a 560"),
    ("costas", "3", "facas", "vai de 0,51% a 2,50%"),
])
def test_validar_recusa(chave, texto, peca, trecho):
    valor, erro = validar_propriedade(chave, texto, peca)
    assert valor is None and trecho in erro


def test_ler_e_juntar_guardam_a_posicao():
    texto = "ataque:470||mp:5.1||costas:3.25"
    slots = ler_propriedades(texto, "arma")
    assert slots == [("ataque", 470), None, ("mp", 5.1), None,
                     ("costas", 3.25)]
    assert len(slots) == SLOTS_PROPRIEDADES
    assert juntar_propriedades(slots) == texto
    assert juntar_propriedades([None] * 5) == ""
    assert ler_propriedades(None) == [None] * 5
    assert ler_propriedades(float("nan")) == [None] * 5


def test_ler_ignora_slot_quebrado_ou_fora_do_intervalo():
    slots = ler_propriedades("x:3|ataque:9999|ataque|critico:2", "arma")
    assert slots == [None, None, None, ("critico", 2), None]


def test_recomendadas_na_peca_sem_repetir_e_no_maximo_5():
    assert recomendadas_na_peca([("ataque", 400)] * 2 + [("defesa", 140)]) == 1
    todas = [(c, intervalo_propriedade(c)[0]) for c in RECOMENDADAS]
    assert recomendadas_na_peca(todas) == 5


def test_aviso_do_mp_sempre_que_escolhido():
    assert avisos_propriedades(["mp"]) == [AVISO_MP]
    assert "92%+" in AVISO_MP
    assert avisos_propriedades(["ataque", "critico"]) == []


def test_avisos_de_nao_recomendada_e_repetida():
    avisos = avisos_propriedades(["ataque", "ataque", "defesa"])
    assert "Ataque está repetida." in avisos
    defesa = next(a for a in avisos if a.startswith("Defesa"))
    assert "não é recomendada" in defesa and "Dano Crítico" in defesa


def test_formatar():
    assert formatar_propriedade("ataque", 470.0) == "470"
    assert formatar_propriedade("dano_critico", 29.4) == "29,40%"


def test_colunas_do_banco_e_rotulos():
    extras = db.EXTRAS_OPCIONAIS["pecas_void"]
    for peca in PECAS_COM_PROPRIEDADES:
        coluna = coluna_propriedades(peca)
        assert coluna in extras
        rotulo = ROTULOS_COLUNAS[coluna_banco(coluna)]
        # o rotulo da tela volta para a coluna do banco
        assert coluna_banco(rotulo) == coluna_banco(coluna)


def test_gravacao_e_texto():
    linha = {"Nome": "Ai", "Propriedades Escudo": "ataque:470||||"}
    saida = db._limpar(linha, "pecas_void", {"prop_escudos"})
    assert saida["prop_escudos"] == "ataque:470||||"


# ------------------------------------------------------------- o card --
DADOS = {"nome": "Teste Vista", "pecas": {
    "proparma": "ataque:545|mp:6|defesa:140||",
    "pedraarma": "18|10% Dano Crítico"}}


def _card(canvas, dados=None):
    from card_personagem import CardPersonagem
    CardPersonagem._vistas.pop(DADOS["nome"], None)
    return CardPersonagem(canvas, 0, 0, dict(dados or DADOS))


def test_card_comeca_em_cartas_e_as_setas_trocam(raiz):
    import tkinter as tk
    canvas = tk.Canvas(raiz)
    try:
        card = _card(canvas)
        assert card.vista_void == "cartas"
        assert canvas.find_withtag(f"{card.tag}_pedra_arma")
        assert not canvas.find_withtag(f"{card.tag}_prop_arma")
        altura = card.altura
        card.trocar_vista(1)
        raiz.update()                       # o redesenho e depois do clique
        assert card.vista_void == "propriedades"
        assert card.altura == altura
        assert not canvas.find_withtag(f"{card.tag}_pedra_arma")
        # as 12 pecas ganham os quadradinhos
        for peca in PECAS_COM_PROPRIEDADES:
            assert canvas.find_withtag(f"{card.tag}_prop_{peca}"), peca
        # a vista fica guardada para o card refeito
        assert _card_sem_limpar(canvas).vista_void == "propriedades"
        card.trocar_vista(-1)
        raiz.update()
        assert card.vista_void == "cartas"
    finally:
        canvas.destroy()


def _card_sem_limpar(canvas):
    from card_personagem import CardPersonagem
    return CardPersonagem(canvas, 0, 0, dict(DADOS))


def test_bolinha_so_nas_recomendadas(raiz):
    import tkinter as tk
    from card_personagem import CardPersonagem
    canvas = tk.Canvas(raiz)
    try:
        CardPersonagem._vistas[DADOS["nome"]] = "propriedades"
        card = CardPersonagem(canvas, 0, 0, dict(DADOS))
        ovais = [i for i in canvas.find_withtag(f"{card.tag}_prop_arma")
                 if canvas.type(i) == "oval"]
        assert len(ovais) == 2              # ataque e mp; a defesa nao
    finally:
        CardPersonagem._vistas.pop(DADOS["nome"], None)
        canvas.destroy()


def test_clique_na_linha_abre_a_edicao_e_nao_o_personagem(raiz):
    import tkinter as tk
    from card_personagem import CardPersonagem
    canvas = tk.Canvas(raiz)
    abertos, editados = [], []
    try:
        CardPersonagem._vistas[DADOS["nome"]] = "propriedades"
        card = CardPersonagem(canvas, 0, 0, dict(DADOS),
                              ao_abrir=lambda d: abertos.append(d),
                              ao_propriedades=lambda n, p: editados.append(
                                  (n, p)))
        card._clicar_propriedades("asas")
        card._clicar_card()
        assert editados == [(DADOS["nome"], "asas")]
        assert abertos == []
    finally:
        CardPersonagem._vistas.pop(DADOS["nome"], None)
        canvas.destroy()


# ---------------------------------------------------- a edicao rapida --
def test_edicao_rapida_grava_avisa_e_trava_slot_incompleto(raiz):
    import pandas as pd
    from config_app import ABA_PECAS
    from janela_propriedades import JanelaPropriedades

    log = []
    raiz.dfs = {ABA_PECAS: pd.DataFrame([{
        "Nome": "Ai", "Propriedades Arma": "ataque:470|critico:2.1|||"}])}
    raiz.usar_supabase = False
    raiz._marcar_modificado = lambda: log.append("modificado")
    raiz._atualizar_card = lambda nome: log.append(("card", nome))
    raiz.status = lambda texto: log.append(texto)
    janela = JanelaPropriedades(raiz, "Ai", "arma")
    try:
        # leu o que ja tinha, com a raridade
        assert janela.slots[0][1].get().endswith("Ataque")
        assert janela.slots[0][2].get() == "470"
        assert janela.slots[0][3].cget("text") == "Raro"    # 470 = 54,8%
        # escolhe MP sem valor: erro, aviso do MP e nao troca de peca
        janela.slots[2][1].set("● Recuperação de MP/AP")
        janela._escolher(2)
        assert not janela.slots_validos()
        assert "Digite o valor" in janela.erro.cget("text")
        assert "92%+" in janela.avisos.cget("text")
        janela._andar(1)
        assert janela.peca == "arma"
        # completa: grava no dataframe e atualiza o card
        janela.slots[2][2].insert(0, "7,5")
        janela._aplicar()
        df = raiz.dfs[ABA_PECAS]
        assert df.loc[0, "Propriedades Arma"] == "ataque:470|critico:2.1|mp:7.5||"
        assert ("card", "Ai") in log
        janela._andar(1)
        assert janela.peca == "luvas"
        janela._andar(-2)
        assert janela.peca == "diadema"          # da a volta
        janela.fechar()
        assert log[-1] == "Ai: propriedades alteradas."
    finally:
        for nome in ("dfs", "usar_supabase", "_marcar_modificado",
                     "_atualizar_card", "status"):
            raiz.__dict__.pop(nome, None)
        try:
            janela.destroy()
        except Exception:
            pass


def test_etiqueta_diz_a_vista(raiz):
    import tkinter as tk
    from card_personagem import CardPersonagem
    canvas = tk.Canvas(raiz)
    try:
        card = _card(canvas)

        def etiqueta():
            return [canvas.itemcget(i, "text")
                    for i in canvas.find_withtag(f"{card.tag}_etiqueta")
                    if canvas.type(i) == "text"]
        assert etiqueta() == ["CARTAS · PEDRAS"]
        card.trocar_vista(1)
        raiz.update()
        assert etiqueta() == ["PROPRIEDADES"]
    finally:
        CardPersonagem._vistas.pop(DADOS["nome"], None)
        canvas.destroy()


def test_barra_do_rodape_mostra_o_destino_e_a_etiqueta_troca(raiz):
    import tkinter as tk
    from card_personagem import CardPersonagem
    canvas = tk.Canvas(raiz)
    try:
        card = _card(canvas)

        def textos(sufixo):
            return [canvas.itemcget(i, "text")
                    for i in canvas.find_withtag(f"{card.tag}_{sufixo}")
                    if canvas.type(i) == "text"]
        assert "VER PROPRIEDADES" in textos("vista_1")
        assert textos("vista_0") == ["‹"]
        # a barra fica abaixo da ultima peca e dentro do painel
        ultima = canvas.bbox(*canvas.find_withtag(f"{card.tag}_pedra_arma"))
        barra = canvas.bbox(*canvas.find_withtag(f"{card.tag}_vista_1"))
        assert barra[1] > ultima[3]
        card.trocar_vista(1)
        raiz.update()
        assert "VER CARTAS · PEDRAS" in textos("vista_1")
    finally:
        CardPersonagem._vistas.pop(DADOS["nome"], None)
        canvas.destroy()


def test_etiqueta_responde_ao_clique(raiz):
    import tkinter as tk
    from card_personagem import CardPersonagem
    canvas = tk.Canvas(raiz)
    try:
        card = _card(canvas)
        assert canvas.tag_bind(f"{card.tag}_etiqueta", "<Button-1>")
        assert canvas.tag_bind(f"{card.tag}_vista_0", "<Button-1>")
        assert canvas.tag_bind(f"{card.tag}_vista_1", "<Button-1>")
    finally:
        CardPersonagem._vistas.pop(DADOS["nome"], None)
        canvas.destroy()
