# -*- coding: utf-8 -*-
"""
Le do jogo a tela "Colecao de Herois de Vermecia" > Visual Chase (item 39):
o nivel da colecao e os 12 status do "Efeito Total de Colecao".

As posicoes sao de 1920x1080 (o print chega recortado e levado a essa
escala). O OCR do Windows erra textos curtos ("+ 0") e troca o "+" por "4";
por isso cada valor vai para uma folha SEM o sinal, colado no nome do status,
e so vale se:
  - o nome da linha e o esperado (a lista e mesmo a dos 12 status);
  - duas folhas diferentes deram o mesmo valor;
  - o valor cabe no maximo, e esta no maximo se (e so se) o nome esta amarelo.
Linha que nao passa fica de fora (nunca um valor chutado).
"""

import difflib
import re

import numpy as np
from PIL import Image

import ocr_windows
import visual_chase as vc

# o pedaco da tela que interessa (x1, y1, x2, y2 em 1920x1080)
AREA = (360, 105, 1560, 1005)
AREA_DAS_GUIAS = (360, 105, 960, 135)    # so a barra das guias (teste barato)
GUIAS = [(380, 115, 410, 125), (640, 115, 670, 125), (900, 115, 930, 125)]
NIVEL = (1290, 490, 1410, 534)
LINHAS_Y = (655, 686, 716, 745, 775, 804, 834, 865, 894, 924, 953, 983)
NOME_X = (1163, 1428)
VALOR_X = (1428, 1540)
MEIA_LINHA = 13
FIM_DO_VALOR = 1527                  # os valores terminam alinhados aqui
# como aparece na folha (o jogo escreve "Aumento da Chance de Critico")
NOMES = {"chance_critico": "Aumento da Chance de Crítico", "hp": "Ataque HP"}
MINIMO_DE_LINHAS = 9                 # nomes reconhecidos para ser esta lista
# (espaco entre nome e valor, escala) de cada folha; para ao ler tudo
FOLHAS = [(8, 1), (9, 1.25), (6, 1.5), (7, 0.85)]
ACESO = 95                           # o texto e claro num fundo quase preto
FUNDO = (25, 26, 38)
_LETRAS = str.maketrans({"O": "0", "o": "0", "Q": "0", "D": "0", "l": "1",
                         "I": "1", "|": "1", "S": "5", "s": "5", "B": "8",
                         "Z": "2", "z": "2"})


def _corte(img, caixa):
    x, y = AREA[0], AREA[1]
    return img.crop((caixa[0] - x, caixa[1] - y, caixa[2] - x, caixa[3] - y))


def _colunas(img):
    """Os trechos de colunas acesas: [(x1, x2, altura do desenho)]."""
    aceso = np.asarray(img).max(2) > ACESO
    xs = np.flatnonzero(aceso.any(0))
    if not len(xs):
        return []
    blocos = np.split(xs, np.flatnonzero(np.diff(xs) > 1) + 1)
    trechos = []
    for b in blocos:
        ys = np.flatnonzero(aceso[:, b[0]:b[-1] + 1].any(1))
        trechos.append((int(b[0]), int(b[-1]) + 1, int(ys[-1] - ys[0]) + 1))
    return trechos


def pode_ser(img):
    """Teste barato (AREA ou AREA_DAS_GUIAS): a guia do meio (Visual Chase) acesa em azul e as duas
    vizinhas apagadas."""
    cores = [np.asarray(_corte(img, g)).reshape(-1, 3).mean(0) for g in GUIAS]
    acesa = cores[1][2] > 190 and cores[1][2] - cores[1][0] > 70
    return bool(acesa and all(c[2] < 150 for c in (cores[0], cores[2])))


def _sem_sinal(img):
    """O valor sem o "+"/"-" da frente; None se nao tem o formato certo
    (sinal, vao, numero encostado na direita): algo cobre o valor."""
    trechos = _colunas(img)
    if len(trechos) < 2:
        return None
    altura = max(t[2] for t in trechos)
    i = 0
    while i < len(trechos) and trechos[i][2] <= altura * 0.8:
        i += 1
    if i == 0 or i == len(trechos) or trechos[i][0] - trechos[i - 1][1] < 2:
        return None
    if abs(trechos[-1][1] + VALOR_X[0] - FIM_DO_VALOR) > 5 or altura > 18:
        return None
    return img.crop((trechos[i][0] - 2, 0, trechos[-1][1] + 2, img.height))


def _amarelo(img):
    """O nome da linha esta em amarelo (status completo)?"""
    a = np.asarray(img).astype(int)
    texto = a[a.max(2) > 150]
    return bool(len(texto) and np.median(texto[:, 0] - texto[:, 2]) > 80)


def _folha(pares, vao, escala):
    """Le as linhas ("<nome> <valor>") montadas numa folha so."""
    passo = 46
    folha = Image.new("RGB", (560, passo * len(pares) + 20), FUNDO)
    for i, par in enumerate(pares):
        x = 12
        for peca in par if None not in par else ():
            folha.paste(peca, (x, 12 + i * passo))
            x += peca.width + vao
    if escala != 1:
        folha = folha.resize((int(folha.width * escala),
                              int(folha.height * escala)), Image.LANCZOS)
    lidas = ocr_windows.ler_linhas(folha)
    textos = [""] * len(pares)
    for texto, y in lidas or []:
        i = round((y / escala - 12 - 13) / passo)
        if 0 <= i < len(pares):
            textos[i] = f"{textos[i]} {texto}".strip()
    return textos


def _numero(texto, percentual):
    """O numero no fim da linha: 'x + 1.50%' -> 1.5 ; 'x 7O0' -> 700."""
    # o OCR as vezes separa os digitos ("1 13"): junta todos os do fim
    partes = texto.split()
    inicio = len(partes)
    while inicio and re.fullmatch(r"[\dOoQDlI|SsBZz.,%/°]+", partes[inicio - 1]):
        inicio -= 1
    ultimo = "".join(partes[inicio:])
    if percentual:
        ultimo = re.sub(r"(%|0/0|°/0|0/o)$", "", ultimo.translate(
            str.maketrans({"O": "0", "o": "0"})))
        m = re.fullmatch(r"(\d{1,2})[.,]?(\d\d)", ultimo.translate(_LETRAS))
        return float(f"{m[1]}.{m[2]}") if m else None
    m = re.fullmatch(r"\d{1,4}", ultimo.translate(_LETRAS))
    return int(m[0]) if m else None


def _parecido(texto, nome):
    """O nome lido e o esperado? (o OCR come espacos e troca letras)"""
    lido, nome = (re.sub(r"[^a-zç]", "", t.lower()) for t in (texto, nome))
    return difflib.SequenceMatcher(None, lido, nome).ratio() >= 0.6


def _dois_iguais(valores):
    """O valor que apareceu em duas leituras; None se nenhum ou se dois
    valores diferentes se repetiram."""
    repetidos = {v for v in valores if v is not None and valores.count(v) >= 2}
    return repetidos.pop() if len(repetidos) == 1 else None


def ler(img):
    """{"nivel": int ou None, "status": {chave: valor}} da AREA em 1080p, com
    so o que foi lido com certeza; None se a lista nao esta na tela."""
    nomes, valores = [], []
    for y in LINHAS_Y:
        faixa = (y - MEIA_LINHA, y + MEIA_LINHA + 1)
        nome = _corte(img, (NOME_X[0], faixa[0], NOME_X[1], faixa[1]))
        trechos = _colunas(nome)
        nomes.append(nome.crop((max(0, trechos[0][0] - 2), 0, trechos[-1][1] + 2,
                                nome.height)) if trechos else None)
        valores.append(_sem_sinal(_corte(
            img, (VALOR_X[0], faixa[0], VALOR_X[1], faixa[1]))))
    nivel = _corte(img, NIVEL)
    trechos = _colunas(nivel)
    # os digitos do nivel sao maiores: vao na altura das outras linhas
    nivel = (nivel.crop((trechos[0][0] - 2, 6, trechos[-1][1] + 2, 38))
             .resize((max(1, int((trechos[-1][1] - trechos[0][0] + 4) * 27 / 32)), 27),
                     Image.LANCZOS) if trechos else None)

    # "HP 0" sozinho e curto demais para o OCR achar: vai "Ataque HP 0"
    pares = [(nomes[0],) + par if status[0] == "hp" else par
             for status, par in zip(vc.STATUS, zip(nomes, valores))]
    pares.append((nomes[0], nivel))
    leituras, certos = [], None
    for vao, escala in FOLHAS:
        leituras.append(_folha(pares, vao, escala))
        if len(leituras) < 2:
            continue
        certos = _conferir(leituras, nomes)
        if certos and len(certos["status"]) == len(vc.STATUS) \
                and certos["nivel"] is not None:
            break                                     # leu tudo
    return certos


def _conferir(leituras, nomes):
    status, achados = {}, 0
    for i, (chave, nome, _curto, maximo, percentual) in enumerate(vc.STATUS):
        textos = [linha[i] for linha in leituras]
        if not any(_parecido(re.split(r"[\d+]", t)[0], NOMES.get(chave, nome))
                   for t in textos):
            continue
        achados += 1
        valor = _dois_iguais([_numero(t, percentual) for t in textos])
        if valor is None or valor > abs(maximo) or \
                (valor == abs(maximo)) != _amarelo(nomes[i]):
            continue
        status[chave] = -valor + 0.0 if maximo < 0 else valor
    if achados < MINIMO_DE_LINHAS:
        return None
    return {"nivel": _dois_iguais([_numero(linha[-1], False) for linha in leituras]),
            "status": status}
