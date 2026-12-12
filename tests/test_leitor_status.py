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
