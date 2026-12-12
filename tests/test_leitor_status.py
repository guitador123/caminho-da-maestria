"""O leitor do Status no app (sobreposicao, fase 2) le igual ao do bot."""

import json
import os
import shutil
import struct
import subprocess

import numpy as np
import pytest
from PIL import Image

import leitor_status

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS = os.path.join(RAIZ, "tests", "dados", "bot_discord")
FUNCAO = os.path.join(RAIZ, "supabase", "functions", "bot-discord", "index.ts")
ARQUIVOS = ["status_zero.png", "status_uno.png", "status_ereb_verde.png",
            "tela_cheia_zero.png", "tela_cheia_ereb_verde.jpg"]
ESPERADO = {
    "status_zero.png": (1344318, 40593, 23038, 102.68, 946.13),
    "tela_cheia_zero.png": (1344318, 40593, 23038, 102.68, 946.13),
    "status_uno.png": (1909713, 45368, 31658, 120.52, 1074.6),
    "status_ereb_verde.png": (1300406, 36444, 22065, 120.91, 938.09),
    "tela_cheia_ereb_verde.jpg": (1300406, 36444, 22065, 120.91, 938.09),
}


def _pixels(nome):
    return np.asarray(Image.open(os.path.join(DADOS, nome)).convert("RGB"))


@pytest.mark.parametrize("nome", ARQUIVOS)
def test_le_os_prints(nome):
    r = leitor_status.ler_status(_pixels(nome))
    assert (r["ataque_total"], r["ataque"], r["ataque_especial"], r["critico"],
            r["dano_critico"]) == ESPERADO[nome]
    assert r["dano_costas"] is None                 # cortado nos prints


def test_outra_tela_ou_tamanho_nao_le():
    assert leitor_status.ler_status(np.full((300, 400, 3), (86, 105, 143), np.uint8)) is None
    assert leitor_status.ler_status(np.zeros((720, 1280, 3), np.uint8)) is None


def test_le_exatamente_igual_ao_bot(tmp_path):
    """Os mesmos pixels nos dois leitores dao os mesmos numeros."""
    node = shutil.which("node")
    if not node:
        pytest.skip("sem Node")
    url = "file:///" + FUNCAO.replace("\\\\", "/").replace("\\", "/")
    for nome in ARQUIVOS:
        im = Image.open(os.path.join(DADOS, nome)).convert("RGBA")
        arq = tmp_path / "p.rgba"
        arq.write_bytes(struct.pack("<II", *im.size) + im.tobytes())
        script = (f"const m = await import({json.dumps(url)});"
                  "const fs = await import('node:fs');"
                  f"const b = fs.readFileSync({json.dumps(str(arq))});"
                  "console.log(JSON.stringify(m.lerStatusDosPixels(b.subarray(8),"
                  " b.readUInt32LE(0), b.readUInt32LE(4))));")
        saida = subprocess.run([node, "--input-type=module", "-e", script],
                               capture_output=True, text=True, encoding="utf-8")
        assert saida.returncode == 0, saida.stderr
        bot = json.loads(saida.stdout.strip().splitlines()[-1])
        bot.pop("tela_de_status", None)
        app = leitor_status.ler_status(np.asarray(im.convert("RGB")))
        assert app == bot, nome


def test_modelos_do_app_iguais_aos_do_bot():
    saida = subprocess.run(["python", os.path.join(RAIZ, "tools", "calibrar_bot_discord.py"),
                            "--conferir"], capture_output=True, text=True,
                           encoding="utf-8", timeout=120)
    assert "iguais ao app" in saida.stdout, saida.stdout + saida.stderr


# ------------------------------------- Level Chaser no canto (12/12) ------
NIVEL = os.path.join(RAIZ, "tests", "dados", "nivel")
RESOLUCOES = [(1128, 634), (1280, 720), (1366, 768), (1600, 900),
              (1760, 990), (1920, 1080), (2560, 1440)]


@pytest.mark.parametrize("valor", ["448", "460"])
def test_le_o_level_chaser_em_cada_resolucao(valor):
    rec = Image.open(os.path.join(NIVEL, f"{valor}.png")).convert("RGB")
    for w, h in RESOLUCOES:
        menor = rec.resize((round(rec.width * w / 1920), round(rec.height * h / 1080)),
                           Image.LANCZOS)
        assert leitor_status.ler_nivel_chaser(
            np.asarray(leitor_status.para_1080(menor, rec.size))) == int(valor), (w, h)


def test_sem_o_numero_dourado_nao_inventa():
    fundo = np.full((36, 255, 3), (30, 36, 52), np.uint8)
    assert leitor_status.ler_nivel_chaser(fundo) is None
    # o Ataque Total da Status (7 digitos laranja) nao passa por nivel
    assert leitor_status.ler_nivel_chaser(_pixels("status_zero.png")) is None


def test_calibracao_das_fontes_em_dia():
    saida = subprocess.run(["python", os.path.join(RAIZ, "tools", "calibrar_fontes.py"),
                            "--conferir"], capture_output=True, text=True,
                           encoding="utf-8", timeout=120)
    assert saida.stdout.startswith("iguais"), saida.stdout + saida.stderr



# ------------------------------------------- nivel de colecao (12/12) -----
@pytest.mark.parametrize("fonte", ["colecao_selo", "colecao_total"])
def test_le_a_colecao_em_cada_resolucao(fonte):
    rec = Image.open(os.path.join(RAIZ, "tests", "dados", fonte, "1501.png")).convert("RGB")
    for w, h in RESOLUCOES:
        menor = rec.resize((round(rec.width * w / 1920), round(rec.height * h / 1080)),
                           Image.LANCZOS)
        assert leitor_status.ler_numero(
            np.asarray(leitor_status.para_1080(menor, rec.size)), fonte) == 1501, (w, h)


def test_colecao_so_na_tela_certa():
    """Cada fonte confere o fundo: o selo (dourado) nao passa pelo painel
    grande (azul) e vice-versa; 1 digito solto (outro texto) nao conta."""
    selo = np.asarray(Image.open(os.path.join(RAIZ, "tests", "dados", "colecao_selo",
                                              "1501.png")).convert("RGB"))
    total = np.asarray(Image.open(os.path.join(RAIZ, "tests", "dados", "colecao_total",
                                               "1501.png")).convert("RGB"))
    assert leitor_status.ler_numero(selo, "colecao_total") is None
    assert leitor_status.ler_numero(total, "colecao_selo") is None
    um = np.full((18, 40, 3), (200, 150, 40), np.uint8)      # fundo dourado
    um[5:14, 18:21] = 255                                     # um "1" branco
    assert leitor_status.ler_numero(um, "colecao_selo") is None
