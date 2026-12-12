"""
Calibra a leitura dos numeros de outras telas do jogo (sobreposicao, 12/12).

    python tools/calibrar_fontes.py              # regera src/modelos_fontes.json
    python tools/calibrar_fontes.py --conferir   # so confere

Fontes (src/leitor_status.py, FONTES):
  nivel          o Level Chaser "(460)" ao lado do icone (dourado, ~13 px)
  colecao_selo   o selo do botao "Recompensas de Colecao" (branco, ~10 px)
  colecao_total  "Nivel de Colecao Total" (branco, ~23 px)

Os modelos de cada fonte saem dos recortes em tests/dados/<fonte>/<valor>.png
(a area da fonte na escala de 1920x1080; o do nivel so com os pixels
dourados, para o nick nao ir para o repositorio), cada um reduzido para as 7
resolucoes 16:9. Para melhorar (digitos que ainda nao apareceram): ponha um
recorte novo com o nome do valor e rode de novo.
"""

import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import leitor_status as L  # noqa: E402

DADOS = os.path.join(RAIZ, "tests", "dados")
SAIDA = os.path.join(RAIZ, "src", "modelos_fontes.json")
RESOLUCOES = [(1128, 634), (1280, 720), (1366, 768), (1600, 900),
              (1760, 990), (1920, 1080), (2560, 1440)]


def variantes(recorte):
    """O recorte como o jogo desenharia em cada resolucao (reduzido e de
    volta para a escala de 1080, o mesmo caminho da sobreposicao)."""
    for w, h in RESOLUCOES:
        menor = recorte.resize((round(recorte.width * w / 1920),
                                round(recorte.height * h / 1080)), Image.LANCZOS)
        yield (w, h), np.asarray(L.para_1080(menor, recorte.size))


def amostras(fonte):
    pasta = os.path.join(DADOS, fonte)
    if not os.path.isdir(pasta):
        return
    for arq in sorted(os.listdir(pasta)):
        valor = os.path.splitext(arq)[0]
        if arq.lower().endswith(".png") and valor.isdigit():
            yield valor, Image.open(os.path.join(pasta, arq)).convert("RGB")


def main(argv):
    todos = {}
    for fonte in L.FONTES:
        modelos = []
        for valor, recorte in amostras(fonte):
            for res, pixels in variantes(recorte):
                glifos = L.glifos_da_fonte(pixels, fonte) or []
                if len(glifos) != len(valor):
                    print(f"  aviso: {fonte} {valor} em {res}: {len(glifos)} glifos (ficou de fora)")
                    continue
                for g, car in zip(glifos, valor):
                    modelos.append({"car": car, "aspecto": round(g["aspecto"], 3),
                                    "f": [round(float(x), 2) for x in g["f"]]})
        todos[fonte] = modelos
    novo = json.dumps(todos, separators=(",", ":"))
    atual = open(SAIDA, encoding="utf-8").read() if os.path.exists(SAIDA) else ""
    if "--conferir" in argv:
        print("iguais" if novo == atual else "DIFERENTES")
    elif novo != atual:
        with open(SAIDA, "w", encoding="utf-8") as arq:
            arq.write(novo)
        L._MODELOS_FONTES.clear()
        print("src/modelos_fontes.json: " +
              ", ".join(f"{f} {len(m)}" for f, m in todos.items()))
    erros = 0
    for fonte in L.FONTES:
        for valor, recorte in amostras(fonte):
            lidos = [L.ler_numero(p, fonte) for _r, p in variantes(recorte)]
            certos = all(x == int(valor) for x in lidos)
            erros += 0 if certos else 1
            print(f"  {fonte} {valor}: {'OK' if certos else 'ERROS'} {lidos}")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
