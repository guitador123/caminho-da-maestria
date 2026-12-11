"""Edicao rapida do Despertar e da Libertacao (11/12)."""

import pytest

from janela_despertar import CONTADORES, ESTADOS, ler_contador, valor_do_contador


@pytest.mark.parametrize("valor, numero", [
    ("13 / 13", 13), ("7/9", 7), (7, 7), (7.0, 7), ("3", 3),
    ("", 0), (None, 0), (float("nan"), 0), ("abc", 0), ("-2 / 9", 0),
])
def test_le_o_contador_em_qualquer_formato(valor, numero):
    assert ler_contador(valor) == numero


def test_despertar_grava_fracao_e_libertacao_so_o_numero():
    assert valor_do_contador(7, 13, True) == "7 / 13"
    assert valor_do_contador(7, 9, False) == 7
    assert valor_do_contador(20, 9, False) == 9          # nao passa do maximo
    assert valor_do_contador(-1, 4, False) == 0


def test_os_4_contadores_e_os_estados_da_janela_completa():
    assert [(c[0], c[3]) for c in CONTADORES] == [
        ("nucleo", 13), ("nucleos_epicos", 9),
        ("libertacao_nucleos", 9), ("libertacao_epicos", 4)]
    from janela_personagem import (OPCOES_DESPERTAR_EPICOS, OPCOES_DESPERTAR_NUCLEOS,
                                   OPCOES_LIBERTACAO_EPICOS, OPCOES_LIBERTACAO_NUCLEOS)
    # os mesmos maximos dos dropdowns da janela do personagem
    assert [o[-1] for o in (OPCOES_DESPERTAR_NUCLEOS, OPCOES_DESPERTAR_EPICOS,
                            OPCOES_LIBERTACAO_NUCLEOS, OPCOES_LIBERTACAO_EPICOS)] == \
        ["13 / 13", "9 / 9", "9 / 9", "4 / 4"]
    assert ESTADOS == ["FALSO", "VERDADEIRO", "INEXISTENTE"]


def test_clicar_no_bloco_abre_a_edicao_rapida_e_nao_a_do_personagem(raiz):
    import tkinter as tk
    from card_personagem import CardPersonagem
    canvas = tk.Canvas(raiz)
    abertos, personagem = [], []
    try:
        card = CardPersonagem(canvas, 0, 0, {"nome": "Ereb", "nucleo": "13 / 13"},
                              ao_abrir=lambda d: personagem.append(d),
                              ao_despertar=abertos.append)
        assert canvas.find_withtag(f"{card.tag}_despertar")
        card._clicar_despertar()
        assert abertos == ["Ereb"]
        assert card._clique_tratado is True     # o clique do card ignora
        # sem o callback (cards da Guilda, so ver) nao ha area clicavel
        ver = CardPersonagem(canvas, 0, 0, {"nome": "Ai"})
        assert not canvas.find_withtag(f"{ver.tag}_despertar")
    finally:
        canvas.destroy()
