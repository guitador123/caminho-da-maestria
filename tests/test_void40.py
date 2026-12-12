"""Void Unificado/Apocalipse no 40 (12/12): o numero vira botao e tira 40."""

import tkinter as tk

import pandas as pd
import pytest

from app_missao import MissaoMixin
from config_app import ABA_GERAL, ABA_SEMANAIS
from dados_app import VOID_TROCA, pode_usar_void, usar_void


@pytest.mark.parametrize("valor, pode, depois", [
    (0, False, 0), (39, False, 39), (40, True, 0), (46, True, 6),
    (85, True, 45), ("46", True, 6), (None, False, 0), (-3, False, 0)])
def test_regra_do_40(valor, pode, depois):
    assert VOID_TROCA == 40
    assert pode_usar_void(valor) is pode
    assert usar_void(valor) == depois


class _App(MissaoMixin):
    """So o que o "Usar 40" usa (o after do Tk vira uma lista)."""

    def __init__(self):
        self.dfs = {
            ABA_GERAL: pd.DataFrame([
                {"Nome": "Ai", "Vazio Uni.": 46, "Vazio Apo.": 39},
                {"Nome": "Lire", "Vazio Uni.": 80, "Vazio Apo.": 40}]),
            ABA_SEMANAIS: pd.DataFrame([{"Nome": "Ai"}, {"Nome": "Lire"}]),
        }
        self.usar_supabase = False
        self.agendados = {}
        self.redesenhados = []

    def after(self, _ms, funcao):
        job = f"job{len(self.agendados)}"
        self.agendados[job] = funcao
        return job

    def after_cancel(self, job):
        self.agendados.pop(job, None)

    def _atualizar_card(self, nome):
        self.redesenhados.append(nome)

    def _atualizar_cards(self):
        pass

    def _marcar_modificado(self):
        pass

    def status(self, texto):
        self.ultimo_status = texto

    def valor(self, nome, coluna):
        df = self.dfs[ABA_GERAL]
        return int(df.loc[df["Nome"] == nome, coluna].iloc[0])


def test_usar_tira_40_so_do_personagem_certo():
    app = _App()
    assert app.clicar_void40("Ai", "vazio_uni")
    assert app.valor("Ai", "Vazio Uni.") == 6
    assert app.valor("Lire", "Vazio Uni.") == 80
    assert app.void40_pendentes("Ai") == ["vazio_uni"]
    assert app.void40_pendentes("Lire") == []
    assert "Void Unificado: 46 → 6" in app.ultimo_status


def test_abaixo_de_40_nao_faz_nada():
    app = _App()
    assert not app.clicar_void40("Ai", "vazio_apo")
    assert app.valor("Ai", "Vazio Apo.") == 39
    assert app.void40_pendentes("Ai") == []


def test_desfazer_devolve_os_40():
    app = _App()
    app.clicar_void40("Lire", "vazio_apo")
    assert app.valor("Lire", "Vazio Apo.") == 0
    assert app.clicar_void40("Lire", "vazio_apo", desfazer=True)
    assert app.valor("Lire", "Vazio Apo.") == 40
    assert app.void40_pendentes("Lire") == []
    assert not app.agendados                    # o prazo foi cancelado
    # sem nada pendente, desfazer nao mexe
    assert not app.desfazer_void40("Lire", "vazio_apo")
    assert app.valor("Lire", "Vazio Apo.") == 40


def test_o_desfazer_some_depois_do_prazo():
    app = _App()
    app.clicar_void40("Ai", "vazio_uni")
    (expirar,) = app.agendados.values()
    expirar()
    assert app.void40_pendentes("Ai") == []
    assert app.valor("Ai", "Vazio Uni.") == 6   # o uso continua valendo
    assert not app.desfazer_void40("Ai", "vazio_uni")


def test_usar_duas_vezes_seguidas():
    app = _App()
    app.clicar_void40("Lire", "vazio_uni")
    app.clicar_void40("Lire", "vazio_uni")
    assert app.valor("Lire", "Vazio Uni.") == 0
    assert len(app.agendados) == 1             # so um prazo por contador


# ----------------------------------------------------------- o card ------
@pytest.fixture
def canvas():
    try:
        raiz = tk.Tk()
    except tk.TclError:
        pytest.skip("sem tela")
    raiz.withdraw()
    c = tk.Canvas(raiz, width=400, height=900)
    yield c
    raiz.destroy()


def _card(canvas, **dados):
    from card_personagem import CardPersonagem
    base = {"nome": "Ai", "torre": "30 / 30", "semanais": {}}
    cliques = []
    card = CardPersonagem(canvas, 0, 0, dict(base, **dados),
                          ao_void40=lambda *a: cliques.append(a))
    return card, cliques


def _itens(canvas, card, coluna):
    return canvas.find_withtag(f"{card.tag_missao}_v40_{coluna}")


def test_card_vira_botao_so_com_40_ou_mais(canvas):
    card, _ = _card(canvas, vazio_uni=46, vazio_apo=39)
    assert card._void40_colunas() == {"vazio_uni": "usar"}
    assert _itens(canvas, card, "vazio_uni")
    assert not _itens(canvas, card, "vazio_apo")


def test_card_nao_muda_de_altura(canvas):
    com, _ = _card(canvas, vazio_uni=46, vazio_apo=40)
    sem, _ = _card(canvas, vazio_uni=1, vazio_apo=1)
    assert com.altura == sem.altura


def test_card_mouse_mostra_menos_40_e_clique_avisa(canvas):
    card, cliques = _card(canvas, vazio_uni=46, vazio_apo=0)
    (texto,) = [i for i in _itens(canvas, card, "vazio_uni")
                if canvas.type(i) == "text"]
    assert canvas.itemcget(texto, "text") == "46"
    card._clicar_void40("vazio_uni", False)
    canvas.update()
    assert cliques == [("Ai", "vazio_uni", False)]
    assert card._clique_tratado               # nao abre a edicao


def test_card_pendente_mostra_desfazer(canvas):
    card, _ = _card(canvas, vazio_uni=6, vazio_apo=0, void_desfazer=["vazio_uni"])
    assert card._void40_colunas() == {"vazio_uni": "desfazer"}


def test_card_sem_acao_so_fica_dourado(canvas):
    from card_personagem import CardPersonagem
    card = CardPersonagem(canvas, 0, 0, {"nome": "Ai", "vazio_uni": 46})
    assert card._void40_colunas() == {}
    assert not _itens(canvas, card, "vazio_uni")
