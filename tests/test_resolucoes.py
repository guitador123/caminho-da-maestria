"""Sobreposicao nas resolucoes 16:9 recomendadas pelo jogo.

O jogo poe a interface no mesmo lugar na proporcao. A sobreposicao pega a
area escalada e leva para a escala de 1920x1080 (onde o leitor e os icones
foram calibrados). Aqui o "jogo em outra resolucao" e o print de 1920x1080
reduzido para ela (o recorte do Uno, reduzido na proporcao).
"""

import os

import numpy as np
import pytest
from PIL import Image

import identificar_personagem as ip
import leitor_status as L
import sobreposicao as so

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS = os.path.join(RAIZ, "tests", "dados", "bot_discord")
RECOMENDADAS = [(1128, 634), (1280, 720), (1366, 768), (1600, 900),
                (1760, 990), (1920, 1080), (2560, 1440)]
ESPERADO = {
    "tela_cheia_zero.png": (1344318, 40593, 23038, 102.68, 946.13),
    "tela_cheia_ereb_verde.jpg": (1300406, 36444, 22065, 120.91, 938.09),
    "status_uno.png": (1909713, 45368, 31658, 120.52, 1074.6),
}


def _valores(r):
    return (r["ataque_total"], r["ataque"], r["ataque_especial"], r["critico"],
            r["dano_critico"])


@pytest.mark.parametrize("w, h", RECOMENDADAS)
@pytest.mark.parametrize("arquivo", ["tela_cheia_zero.png", "tela_cheia_ereb_verde.jpg"])
def test_status_em_cada_resolucao(arquivo, w, h):
    tela = Image.open(os.path.join(DADOS, arquivo)).convert("RGB").resize((w, h), Image.LANCZOS)
    caixa = so.caixa_do_status((0, 0, w, h))              # o mesmo caminho do painel
    recorte = L.para_1080(tela.crop(caixa), (405, 310))
    assert _valores(L.ler_status(np.asarray(recorte))) == ESPERADO[arquivo]


@pytest.mark.parametrize("w, h", RECOMENDADAS)
def test_uno_fora_da_calibracao_em_cada_resolucao(w, h):
    rec = Image.open(os.path.join(DADOS, "status_uno.png")).convert("RGB")
    menor = rec.resize((round(rec.width * w / 1920), round(rec.height * h / 1080)),
                       Image.LANCZOS)
    r = L.ler_status(np.asarray(L.para_1080(menor, rec.size)))
    assert _valores(r) == ESPERADO["status_uno.png"]


@pytest.mark.parametrize("w, h", RECOMENDADAS)
def test_icone_do_zero_em_cada_resolucao(w, h, tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    tela = Image.open(os.path.join(DADOS, "tela_cheia_zero.png")).convert("RGB")
    # (o tela_cheia_zero so tem o painel Status: o icone vem do assets/hud,
    # colado no lugar dele numa tela de 1920x1080)
    icone = Image.open(os.path.join(RAIZ, "assets", "hud", "zero.png")).convert("RGB")
    tela.paste(icone, ip.CAIXA[:2])
    tela = tela.resize((w, h), Image.LANCZOS)
    recorte = L.para_1080(tela.crop(ip.caixa_na_tela((0, 0, w, h))), (40, 40))
    assert ip.identificar(np.asarray(recorte)) == "Zero"


HUD = os.path.join(RAIZ, "tests", "dados", "hud")
RECORTES = sorted(os.listdir(HUD))
_ANEIS = {}


def _recorte_na_escala(arquivo):
    """O recorte do icone na escala de 1080 e onde fica o centro do anel."""
    if arquivo not in _ANEIS:
        rec = Image.open(os.path.join(HUD, arquivo)).convert("RGB")
        cx, cy, r = ip.achar_anel(rec)
        escala = ip.RAIO_DO_ANEL / r
        if abs(escala - 1) > 0.02:
            rec = rec.resize((round(rec.width * escala), round(rec.height * escala)),
                             Image.LANCZOS)
            cx, cy = cx * escala, cy * escala
        _ANEIS[arquivo] = (rec, cx, cy)
    return _ANEIS[arquivo]


@pytest.mark.parametrize("arquivo", RECORTES)
def test_icone_de_cada_personagem_em_cada_resolucao(arquivo, tmp_path, monkeypatch):
    """Cada recorte colado no lugar dele numa tela 1080 e reduzido/ampliado
    para as 7 resolucoes: reconhece o personagem certo em todas."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    nome = arquivo.split("_")[0].capitalize()
    rec, cx, cy = _recorte_na_escala(arquivo)
    tela = Image.new("RGB", (1920, 1080), (40, 50, 70))
    tela.paste(rec, (round(ip.CENTRO_DO_ANEL[0] - cx), round(ip.CENTRO_DO_ANEL[1] - cy)))
    for w, h in RECOMENDADAS:
        menor = tela.resize((w, h), Image.LANCZOS)
        pedaco = L.para_1080(menor.crop(ip.caixa_na_tela((0, 0, w, h))), (40, 40))
        assert ip.identificar(np.asarray(pedaco)) == nome, (w, h)


def test_nenhum_par_de_personagens_parecido_demais(tmp_path, monkeypatch):
    import itertools
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    icones = ip.icones_guardados()
    assert len(icones) >= 22
    mais_perto = min(ip.diferenca(icones[a], icones[b])
                     for a, b in itertools.combinations(icones, 2))
    assert mais_perto > ip.LIMITE + 5          # hoje: Arme x Ronan = 36,1
