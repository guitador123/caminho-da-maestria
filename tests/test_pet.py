"""Pet do Sistema de Recompensa (item 20): regra, gravacao e card."""

import pytest

import supabase_db as db
from config_app import ROTULOS_COLUNAS
from dados_app import (COLUNA_PET, TEMPORADAS_PET, juntar_pet, ler_pet,
                       limpar_nome_pet, validar_pet)
from opcoes import coluna_banco


def test_temporadas_de_1_a_11():
    assert TEMPORADAS_PET == list(range(1, 12))


@pytest.mark.parametrize("valor, esperado", [
    ("11|Bolinha", (11, "Bolinha")),
    ("1|Senhor  Pinguim ", (1, "Senhor Pinguim")),
    (" 3 | Fofo", (3, "Fofo")),
    ("11|", (11, "")),
    ("", (None, "")),
    (None, (None, "")),
    ("nan", (None, "")),
    ("12|Fora da lista", (None, "")),
    ("0|Zero", (None, "")),
    ("abc|Quebrado", (None, "")),
])
def test_ler_pet(valor, esperado):
    assert ler_pet(valor) == esperado


@pytest.mark.parametrize("tem, temporada, nome, erro", [
    (False, "", "", None),                  # nao tem: nada a pedir
    (False, "11", "Bolinha", None),         # "Nao tem" ignora os campos
    (True, "11", "Bolinha", None),
    (True, "", "Bolinha", "temporada"),
    (True, "12", "Bolinha", "temporada"),
    (True, "11", "", "nome"),
    (True, "11", "  |  ", "nome"),
])
def test_validar_pet(tem, temporada, nome, erro):
    mensagem = validar_pet(tem, temporada, nome)
    if erro is None:
        assert mensagem is None
    else:
        assert erro in mensagem.lower()


def test_juntar_pet():
    assert juntar_pet(True, "11", " Bolinha ") == "11|Bolinha"
    assert juntar_pet(True, 3, "Fofo") == "3|Fofo"
    assert juntar_pet(False, "11", "Bolinha") == ""
    with pytest.raises(ValueError):
        juntar_pet(True, "", "Bolinha")


def test_nome_sem_separador_e_com_limite():
    assert limpar_nome_pet("Bo|li|nha") == "Bo li nha"
    assert len(limpar_nome_pet("x" * 80)) == 30
    # ida e volta: o '|' do nome nao quebra a leitura
    assert ler_pet(juntar_pet(True, 5, "A|B")) == (5, "A B")


def test_coluna_registrada_e_opcional():
    assert COLUNA_PET == "pet_recompensa"
    assert coluna_banco("Pet de Recompensa") == coluna_banco(COLUNA_PET)
    assert ROTULOS_COLUNAS[coluna_banco(COLUNA_PET)] == "Pet de Recompensa"
    assert COLUNA_PET in db.EXTRAS_OPCIONAIS["personagens"]


def test_gravacao_so_com_a_coluna_no_banco():
    linha = {"Nome": "Ai", "Pet de Recompensa": "11|Bolinha"}
    com = db._limpar(linha, "personagens", {COLUNA_PET})
    assert com[COLUNA_PET] == "11|Bolinha"
    sem = db._limpar(linha, "personagens", ())
    assert COLUNA_PET not in sem
    # vazio (nao tem) vai como texto vazio, nao como None
    vazio = db._limpar({"Pet de Recompensa": None}, "personagens",
                       {COLUNA_PET})
    assert vazio[COLUNA_PET] == ""


def _textos(canvas, card):
    return " ".join(str(canvas.itemcget(i, "text")) for i in card._itens
                    if canvas.type(i) == "text")


def test_card_mostra_o_pet(raiz):
    import tkinter as tk
    from card_personagem import CardPersonagem
    canvas = tk.Canvas(raiz)
    try:
        com = CardPersonagem(canvas, 0, 0, {"nome": "Ai", "pet": "11|Bolinha"})
        textos = _textos(canvas, com)
        assert "PET DE RECOMPENSA" in textos
        assert "Bolinha" in textos and "Temp. 11" in textos
        sem = CardPersonagem(canvas, 400, 0, {"nome": "Lire", "pet": ""})
        textos = _textos(canvas, sem)
        assert "Não tem" in textos and "Temp." not in textos
        # ter ou nao ter pet nao muda a altura do card
        assert com.altura == sem.altura
    finally:
        canvas.destroy()


def test_pet_fica_entre_os_status_e_o_progresso(raiz):
    import tkinter as tk
    from card_personagem import CardPersonagem
    canvas = tk.Canvas(raiz)
    try:
        card = CardPersonagem(canvas, 0, 0, {"nome": "Ai", "pet": "2|Fofo"})
        lay = card._layout()
        assert lay["pet_y"] >= lay["status_y"] + lay["status_h"]
        assert lay["prog_titulo_y"] >= lay["pet_y"] + lay["pet_h"]
    finally:
        canvas.destroy()


def test_nome_comprido_nao_passa_do_chip(raiz):
    import tkinter as tk
    from card_personagem import CardPersonagem
    canvas = tk.Canvas(raiz)
    try:
        card = CardPersonagem(canvas, 0, 0, {
            "nome": "Ai", "pet": "3|Senhor Pinguim de Gelo Eterno do Norte"},
            ao_pet=lambda nome: None)
        itens = canvas.find_withtag(f"{card.tag}_pet")
        nome = next(i for i in itens if canvas.type(i) == "text"
                    and str(canvas.itemcget(i, "text")).startswith("Senhor"))
        chip = next(i for i in itens if canvas.type(i) == "text"
                    and canvas.itemcget(i, "text") == "Temp. 3")
        assert canvas.itemcget(nome, "text").endswith("…")
        assert canvas.bbox(nome)[2] < canvas.bbox(chip)[0]
    finally:
        canvas.destroy()


def test_clicar_no_pet_abre_o_pet_e_nao_o_personagem(raiz):
    import tkinter as tk
    from card_personagem import CardPersonagem
    canvas = tk.Canvas(raiz)
    abertos = []
    try:
        card = CardPersonagem(canvas, 0, 0, {"nome": "Ai", "pet": ""},
                              ao_abrir=lambda d: abertos.append("personagem"),
                              ao_pet=lambda n: abertos.append(("pet", n)))
        # o Tk chama os handlers das DUAS tags (a do pet e a do card)
        card._clicar_pet()
        card._clicar_card()
        assert abertos == [("pet", "Ai")]
        card._clicar_card()               # clique fora do pet: personagem
        assert abertos[-1] == "personagem"
    finally:
        canvas.destroy()


def test_sem_callback_a_faixa_nao_e_clicavel(raiz):
    """Na Guilda (conta de outra pessoa) o card e so para ver."""
    import tkinter as tk
    from card_personagem import CardPersonagem
    canvas = tk.Canvas(raiz)
    try:
        card = CardPersonagem(canvas, 0, 0, {"nome": "Ai", "pet": "1|Fofo"})
        assert canvas.tag_bind(f"{card.tag}_pet", "<Button-1>") == ""
    finally:
        canvas.destroy()
