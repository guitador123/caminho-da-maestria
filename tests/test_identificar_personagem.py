"""Sobreposicao, Fase 3: o personagem pelo icone do canto do jogo."""

import os

import numpy as np
from PIL import Image

import identificar_personagem as ip

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZERO = np.asarray(Image.open(os.path.join(RAIZ, "assets", "hud", "zero.png")).convert("RGB"))


def test_o_app_ja_conhece_o_zero(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert ZERO.shape == (40, 40, 3)
    assert "Zero" in ip.icones_guardados()
    assert ip.identificar(ZERO) == "Zero"


def test_icone_desconhecido_ou_outra_tela_nao_chuta():
    outro = np.full((40, 40, 3), (60, 70, 90), np.uint8)
    assert ip.identificar(outro, {"Zero": ZERO}) is None
    assert ip.identificar(ZERO, {}) is None


def test_dois_parecidos_demais_nao_chuta():
    quase = np.clip(ZERO.astype(int) + 3, 0, 255).astype(np.uint8)
    assert ip.identificar(ZERO, {"Zero": ZERO, "Outro": quase}) is None


def test_ruido_de_jpg_ainda_reconhece():
    ruido = np.clip(ZERO.astype(int) + np.random.default_rng(1).integers(-12, 13, ZERO.shape),
                    0, 255).astype(np.uint8)
    assert ip.identificar(ruido, {"Zero": ZERO}) == "Zero"


def test_ensinar_guarda_neste_pc_e_passa_a_reconhecer(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    ereb = np.full((40, 40, 3), (30, 40, 120), np.uint8)
    ereb[10:30, 10:30] = (200, 180, 90)
    assert ip.identificar(ereb) is None
    ip.ensinar("Ereb", ereb)
    assert os.path.exists(tmp_path / "Caminho da Maestria" / "icones_hud" / "ereb.png")
    assert ip.identificar(ereb) == "Ereb"
    assert ip.identificar(ZERO) == "Zero"           # os do app continuam


def test_caixa_na_proporcao_16_9():
    assert ip.caixa_na_tela((0, 0, 1920, 1080)) == (22, 1026, 62, 1066)
    assert ip.caixa_na_tela((2560, 0, 1920, 1080)) == (2582, 1026, 2622, 1066)
    assert ip.caixa_na_tela((0, 0, 1280, 720)) == (15, 684, 41, 711)
    assert ip.caixa_na_tela((0, 0, 1024, 768)) is None
    # a mascara deixa de fora o selo e a bolinha de aviso, mas pega o rosto
    assert 900 < ip.MASCARA.sum() < 1200


# ------------------------------- print so do icone (recortado, 11/12) -----
DADOS_HUD = os.path.join(RAIZ, "tests", "dados", "hud")
UNO = np.asarray(Image.open(os.path.join(RAIZ, "assets", "hud", "uno.png")).convert("RGB"))


def _abrir(nome):
    return Image.open(os.path.join(DADOS_HUD, nome)).convert("RGB")


def test_acha_o_anel_e_tira_o_icone_do_recorte():
    """O recorte do Uno (o circulo com o selo) vira o mesmo 40x40 que esta
    no app; o do Zero (tirado do print inteiro) bate com o icone dele."""
    uno = ip.recorte_de_um_icone(_abrir("uno_recorte.png"))
    assert ip.diferenca(uno, UNO) == 0
    zero = ip.recorte_de_um_icone(_abrir("zero_recorte.png"))
    assert ip.diferenca(zero, ZERO) < 3


def test_uno_e_zero_bem_diferentes_e_reconhecidos(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert ip.diferenca(UNO, ZERO) > 60
    assert ip.identificar(UNO) == "Uno" and ip.identificar(ZERO) == "Zero"


def test_recorte_em_outra_escala(tmp_path, monkeypatch):
    """Um print do icone tirado em outra resolucao (menor ou maior)."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    original = _abrir("uno_recorte.png")
    for fator in (634 / 1080, 720 / 1080, 1440 / 1080):
        outro = original.resize((round(original.width * fator),
                                 round(original.height * fator)), Image.LANCZOS)
        assert ip.identificar(ip.recorte_de_um_icone(outro)) == "Uno", fator


def test_sem_circulo_nao_inventa():
    assert ip.recorte_de_um_icone(Image.new("RGB", (80, 80), (40, 50, 70))) is None
