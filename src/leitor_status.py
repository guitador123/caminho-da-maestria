# -*- coding: utf-8 -*-
"""
Leitor dos numeros da janela Status do jogo (Fase 2 da sobreposicao).

E o MESMO leitor do bot do Discord (supabase/functions/bot-discord/index.ts),
passo a passo, com os mesmos modelos de digitos (modelos_digitos.json, que
tools/calibrar_bot_discord.py gera junto com o bloco MODELOS do bot). Um
teste confere que os dois leem igual os mesmos prints.

Sem servico externo: compara cada digito com os modelos.
"""

import json
import math
import os

import numpy as np

GW, GH = 7, 11
LIMIAR = 0.4
ORDEM_DAS_LINHAS = ["ataque_total", "ataque", "critico", "dano_critico",
                    "ataque_especial", None, None, None, None, "dano_costas"]
PERCENTUAIS = {"critico", "dano_critico", "dano_costas"}
OBRIGATORIOS = ["ataque_total", "ataque", "ataque_especial", "critico",
                "dano_critico"]
# o painel Status no print 1920x1080 (x, y, largura, altura)
AREA_NA_TELA_CHEIA = (50, 690, 405, 310)

_MODELOS = None


def _arredondar(x):
    """Math.round do JavaScript (.5 sobe), e nao o round do Python."""
    return math.floor(x + 0.5)


def modelos():
    global _MODELOS
    if _MODELOS is None:
        # no codigo-fonte fica ao lado deste arquivo; no .exe, em assets/
        arq = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "modelos_digitos.json")
        if not os.path.exists(arq):
            import caminhos
            arq = os.path.join(caminhos.assets_dir(), "assets", "modelos_digitos.json")
        with open(arq, encoding="utf-8") as f:
            lista = json.load(f)
        _MODELOS = (np.array([m["f"] for m in lista], dtype=np.float64),
                    np.array([m["aspecto"] for m in lista], dtype=np.float64),
                    [m["car"] for m in lista])
    return _MODELOS


# ------------------------------------------- outras resolucoes (16:9) --
def eh_16_9(w, h):
    return w >= 1024 and abs(w / h - 16 / 9) < 0.01


def escalar_caixa(caixa, w, h):
    """Uma caixa (x1, y1, x2, y2) da tela 1920x1080 na tela w x h (o jogo
    poe a interface no mesmo lugar, na proporcao)."""
    x1, y1, x2, y2 = caixa
    sx, sy = w / 1920, h / 1080
    return (round(x1 * sx), round(y1 * sy), round(x2 * sx), round(y2 * sy))


def para_1080(recorte, tamanho):
    """Amplia/reduz o recorte para o tamanho que ele teria em 1920x1080
    (o leitor e os icones foram calibrados nessa escala)."""
    from PIL import Image
    if recorte.size == tamanho:
        return recorte
    return recorte.convert("RGB").resize(tamanho, Image.LANCZOS)


def recorte_do_status(tela):
    """O painel Status, na escala de 1920x1080, de um print 16:9 inteiro."""
    x, y, w, h = AREA_NA_TELA_CHEIA
    caixa = escalar_caixa((x, y, x + w, y + h), *tela.size)
    return para_1080(tela.crop(caixa), (w, h))


def area_do_status(w, h):
    if (w, h) == (1920, 1080):
        return AREA_NA_TELA_CHEIA
    if 150 <= w <= 700 and 120 <= h <= 600:
        return (0, 0, w, h)
    return None


def _linhas(rgb, v):
    H, W = v.shape
    xi = math.floor(W * 0.55)
    tinta = v[:, xi:] > LIMIAR
    tem = tinta.any(axis=1)
    linhas, ini = [], -1
    for y in range(H + 1):
        t = y < H and bool(tem[y])
        if t and ini < 0:
            ini = y
        if not t and ini >= 0:
            linhas.append({"y0": ini, "y1": y - 1})
            ini = -1
    r = rgb[:, xi:, 0].astype(int)
    g = rgb[:, xi:, 1].astype(int)
    b = rgb[:, xi:, 2].astype(int)
    for l in linhas:
        fatia = slice(l["y0"], l["y1"] + 1)
        m = tinta[fatia]
        total = int(m.sum())
        rr, gg, bb = r[fatia][m], g[fatia][m], b[fatia][m]
        laranja = int(((rr > 200) & (bb < 100) & (gg < 215)).sum())
        verde = int(((gg > rr + 60) & (gg > bb + 60)).sum())
        l["laranja"] = total > 0 and laranja / total > 0.5
        l["verde"] = total > 0 and verde / total > 0.3
    return xi, linhas


def _caracteristicas(v, c):
    x0, x1, y0, y1, maxv = c["x0"], c["x1"], c["y0"], c["y1"], c["maxv"]
    bw, bh = x1 - x0 + 1, max(1, y1 - y0 + 1)
    f = np.zeros(GW * GH)
    for cy in range(GH):
        for cx in range(GW):
            s = 0.0
            for sy in range(3):
                for sx in range(3):
                    x = x0 + min(bw - 1, math.floor(((cx + (sx + 0.5) / 3) / GW) * bw))
                    y = y0 + min(bh - 1, math.floor(((cy + (sy + 0.5) / 3) / GH) * bh))
                    s += float(v[y, x])
            f[cy * GW + cx] = s / 9 / (maxv or 1)
    return {"f": f, "aspecto": bw / bh, "bw": bw, "bh": bh, "x0": x0, "x1": x1}


def _glifos_da_linha(v, xi, l, verde):
    W = v.shape[1]
    faixa = v[l["y0"]:l["y1"] + 1]
    tem_tinta = (faixa > LIMIAR).any(axis=0)
    fim = W - 1
    while fim >= xi and not tem_tinta[fim]:
        fim -= 1
    ini, vazio = fim, 0
    x = fim
    while x >= xi:
        if tem_tinta[x]:
            ini, vazio = x, 0
        else:
            vazio += 1
            if vazio >= 6:
                break
        x -= 1
    if fim < xi:
        return []
    maxv = float(faixa[:, ini:fim + 1].max())
    corte = (0.5 if verde else 0.75) * maxv
    tinta = LIMIAR * maxv
    col = (faixa[:, ini:fim + 1] > corte).sum(axis=0)
    blocos, b0 = [], -1
    for i in range(fim - ini + 2):
        t = i <= fim - ini and col[i] > 0
        if t and b0 < 0:
            b0 = ini + i
        if not t and b0 >= 0:
            blocos.append((b0, ini + i - 1))
            b0 = -1
    glifos = []
    for x0, x1 in blocos:
        bw = x1 - x0 + 1
        partes = (max(1, _arredondar((bw + 1) / 9))
                  if bw >= 14 and l["y1"] - l["y0"] < 13 else 1)
        comeco = x0
        for k in range(1, partes):
            alvo = _arredondar(x0 + (bw * k) / partes)
            melhor, menor = alvo, math.inf
            for xx in range(alvo - 3, alvo + 4):
                if xx <= comeco + 2 or xx >= x1 - 2:
                    continue
                soma = float(faixa[:, xx].astype(np.float64).sum())
                if soma < menor:
                    menor, melhor = soma, xx
            glifos.append((comeco, melhor - 1))
            comeco = melhor + 1
        glifos.append((comeco, x1))

    def caixa(x0, x1):
        bloco = faixa[:, x0:x1 + 1] > tinta
        ys = np.nonzero(bloco.any(axis=1))[0]
        if len(ys):
            y0, y1 = l["y0"] + int(ys[0]), l["y0"] + int(ys[-1])
        else:
            y0, y1 = l["y1"], l["y0"]
        return {"x0": x0, "x1": x1, "y0": y0, "y1": y1, "maxv": maxv}

    caixas = [caixa(a, b) for a, b in glifos]
    if not caixas:
        return []
    altura_digito = max(c["y1"] - c["y0"] + 1 for c in caixas)
    largura_digito = 0.7 * altura_digito
    ponto = lambda c: c["y1"] - c["y0"] + 1 <= 4          # noqa: E731
    juntos = []
    for c in caixas:
        ant = juntos[-1] if juntos else None
        baixo = lambda g: g["y1"] - g["y0"] + 1 < 0.75 * altura_digito  # noqa: E731
        if (ant and not ponto(ant) and not ponto(c)
                and c["x1"] - ant["x0"] + 1 <= 1.15 * largura_digito
                and ((c["x0"] - ant["x1"] <= 2
                      and min(ant["x1"] - ant["x0"], c["x1"] - c["x0"]) + 1 < 0.6 * largura_digito)
                     # (resolucao menor: o traco fino do 4 some e sobra um
                     # pedaco baixo, ate 3 px do resto)
                     or (c["x0"] - ant["x1"] <= 3 and (baixo(ant) or baixo(c))))):
            juntos[-1] = caixa(ant["x0"], c["x1"])
        else:
            juntos.append(c)
    return [_caracteristicas(v, c) for c in juntos]


def classificar(glifo, lista=None):
    if glifo["bh"] <= 4:
        return "."
    fs, aspectos, cars = lista or modelos()
    d = ((fs - glifo["f"]) ** 2).sum(axis=1) + 8 * (aspectos - glifo["aspecto"]) ** 2
    return cars[int(np.argmin(d))]


def glifos_do_print(rgb):
    """As linhas do Ataque Total para baixo, com os glifos de cada valor."""
    h, w = rgb.shape[:2]
    area = area_do_status(w, h)
    if area is None:
        return None
    x, y, aw, ah = area
    recorte = rgb[y:y + ah, x:x + aw, :3]
    m = recorte.max(axis=2).astype(np.float64)
    # como no bot: guardado em float32 (Float32Array) e comparado em float64
    v = np.clip((m - 140) / 115, 0, 1).astype(np.float32).astype(np.float64)
    xi, linhas = _linhas(recorte, v)
    ancora = next((i for i, l in enumerate(linhas) if l["laranja"]), -1)
    if ancora < 0:
        return None
    alturas = sorted(l["y1"] - l["y0"] + 1 for l in linhas[ancora + 1:ancora + 5])
    tipica = alturas[len(alturas) // 2] if alturas else 11
    saida = []
    for i, l in enumerate(linhas[ancora:ancora + len(ORDEM_DAS_LINHAS)]):
        saida.append({"cortada": i > 0 and l["y1"] - l["y0"] + 1 < 0.75 * tipica,
                      "glifos": _glifos_da_linha(v, xi, l, l["verde"])})
    return saida


def valor_da_linha(glifos, percentual):
    usados = [g for g in glifos if g["bh"] > 4]
    if percentual and usados:
        direita = max(g["x1"] for g in usados)
        altura = max(g["bh"] for g in usados)
        usados = [g for g in usados if g["x0"] < direita - 1.05 * altura]
    digitos = "".join(classificar(g) for g in usados)
    if not digitos.isdigit():
        return None
    if percentual:
        return int(digitos) / 100 if len(digitos) >= 3 else None
    return int(digitos) if len(digitos) <= 12 else None


def ler_status(rgb):
    """Pixels (altura x largura x 3 ou 4, uint8) -> dict com os 6 valores, ou
    None se nao e a janela Status (ou falta algum obrigatorio)."""
    linhas = glifos_do_print(np.asarray(rgb))
    if not linhas:
        return None
    leitura = {}
    for i, chave in enumerate(ORDEM_DAS_LINHAS):
        if not chave:
            continue
        linha = linhas[i] if i < len(linhas) else None
        if not linha or linha["cortada"] or not linha["glifos"]:
            leitura[chave] = None
            continue
        leitura[chave] = valor_da_linha(linha["glifos"], chave in PERCENTUAIS)
    if any(leitura.get(k) is None for k in OBRIGATORIOS):
        return None
    return leitura


# ------------------------- numeros de outras telas do jogo (12/12) --------
# Cada "fonte" e um numero num lugar fixo da tela (na proporcao), numa cor:
#   nivel          "Lv.90(460)Nick" ao lado do icone: o Level Chaser, dourado,
#                  entre parenteses (acima da barra de EXP, que e laranja).
#                  Com uma janela aberta o jogo escurece o fundo: so e lido
#                  sem janela aberta.
#   colecao_selo   o selo do botao "Recompensas de Colecao" (janela Colecao),
#                  branco e pequeno (~10 px)
#   colecao_total  "Nivel de Colecao Total" (janela Recompensa de Colecao),
#                  branco e grande (~23 px)
# As areas sao da tela 1920x1080. Os modelos de cada fonte ficam em
# modelos_fontes.json (tools/calibrar_fontes.py) e somam com os da Status.


def _dourado(rgb):
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    return (r > 170) & (g > 100) & (b < 120) & (r - b > 90)


def _branco(rgb, limiar=185):
    a = rgb[..., :3].astype(int)
    return (a.min(axis=2) > limiar) & (a.max(axis=2) - a.min(axis=2) < 70)


def _branco_do_selo(rgb):
    # os digitos do selo sao bem pequenos: em resolucao menor o branco fica
    # mais fraco (o fundo do selo e dourado/marrom, nao passa de 160)
    return _branco(rgb, 160)


def _fundo_dourado(rgb):
    a = rgb[..., :3].astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return float(((r > g) & (g > b) & (r > 110) & (r - b > 60)).mean()) > 0.5


def _fundo_azul(rgb):
    a = rgb[..., :3].astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return float(((b > r + 15) & (b > g) & (b < 160)).mean()) > 0.5


# "fundo": a area tem que ter o fundo da tela certa (em outra tela, o mesmo
# lugar tem outros textos brancos). A colecao tem pelo menos 3 digitos:
# outro texto da mesma cor no lugar (ex.: no inventario) sai com 1.
FONTES = {
    "nivel": {"area": (75, 1012, 330, 1048), "cor": _dourado, "parenteses": True,
              "digitos": (1, 3), "fundo": None},
    "colecao_selo": {"area": (1346, 198, 1386, 216), "cor": _branco_do_selo,
                     "parenteses": False, "digitos": (3, 4), "fundo": _fundo_dourado},
    "colecao_total": {"area": (1250, 330, 1334, 370), "cor": _branco,
                      "parenteses": False, "digitos": (3, 4), "fundo": _fundo_azul},
}
AREA_DO_NIVEL = FONTES["nivel"]["area"]
_MODELOS_FONTES = {}


def _arquivo_de_dados(nome):
    arq = os.path.join(os.path.dirname(os.path.abspath(__file__)), nome)
    if not os.path.exists(arq):
        import caminhos
        arq = os.path.join(caminhos.assets_dir(), "assets", nome)
    return arq


def modelos_da_fonte(fonte):
    """Os modelos da Status + os da fonte (modelos_fontes.json)."""
    if fonte not in _MODELOS_FONTES:
        arq = _arquivo_de_dados("modelos_fontes.json")
        extras = []
        if os.path.exists(arq):
            with open(arq, encoding="utf-8") as f:
                extras = json.load(f).get(fonte, [])
        fs, aspectos, cars = modelos()
        if extras:
            fs = np.vstack([fs, np.array([m["f"] for m in extras], dtype=np.float64)])
            aspectos = np.concatenate([aspectos, [m["aspecto"] for m in extras]])
            cars = cars + [m["car"] for m in extras]
        _MODELOS_FONTES[fonte] = (fs, aspectos, cars)
    return _MODELOS_FONTES[fonte]


def ler_numero(rgb, fonte):
    """O numero da `fonte` num recorte da area dela (na escala de 1080);
    None se nao achar um numero com a quantidade certa de digitos."""
    fundo = FONTES[fonte]["fundo"]
    if fundo is not None and not fundo(np.asarray(rgb)):
        return None
    glifos = glifos_da_fonte(rgb, fonte)
    if not glifos:
        return None
    lista = modelos_da_fonte(fonte)
    digitos = "".join(classificar(g, lista) for g in glifos)
    menos, mais = FONTES[fonte]["digitos"]
    if not digitos.isdigit() or not menos <= len(digitos) <= mais:
        return None
    return int(digitos)


def glifos_da_fonte(rgb, fonte):
    """Os glifos (caracteristicas) dos digitos da fonte no recorte."""
    a = np.asarray(rgb)[..., :3]
    m = FONTES[fonte]["cor"](a)
    # so a faixa do texto (a barra de EXP, no nivel, e larga e continua;
    # o texto e picado): fica a faixa de linhas com mais "picos"
    linhas = m.any(axis=1)
    faixas, f0 = [], -1
    for y in range(len(linhas) + 1):
        t = y < len(linhas) and linhas[y]
        if t and f0 < 0:
            f0 = y
        if not t and f0 >= 0:
            faixas.append((f0, y - 1))
            f0 = -1
    if not faixas:
        return None

    def picos(f):
        col = m[f[0]:f[1] + 1].any(axis=0).astype(int)
        return int(np.abs(np.diff(col)).sum())
    y0, y1 = max(faixas, key=picos)
    m = m.copy()
    m[:y0] = False
    m[y1 + 1:] = False
    faixa = m[y0:y1 + 1]
    col = faixa.sum(axis=0)
    blocos, b0 = [], -1
    for x in range(len(col) + 1):
        t = x < len(col) and col[x] > 0
        if t and b0 < 0:
            b0 = x
        if not t and b0 >= 0:
            blocos.append((b0, x - 1))
            b0 = -1
    if not blocos:
        return None

    def altura(x0, x1):
        yy = np.nonzero(m[:, x0:x1 + 1].any(axis=1))[0]
        return int(yy[-1] - yy[0] + 1)

    alturas = {bl: altura(*bl) for bl in blocos}
    largos = [h for (x0, x1), h in alturas.items() if x1 - x0 + 1 > 0.5 * h]
    alt_digito = min(largos) if largos else min(alturas.values())
    if FONTES[fonte]["parenteses"]:
        # o numero sempre vem entre parenteses: o glifo FINO de cada ponta e
        # o parentese (um "1" no meio continua; em resolucao menor o
        # parentese fica quase da altura dos digitos)
        fino = lambda bl: bl[1] - bl[0] + 1 <= 0.5 * alturas[bl]   # noqa: E731
        if blocos and fino(blocos[0]):
            blocos = blocos[1:]
        if blocos and fino(blocos[-1]):
            blocos = blocos[:-1]
    # digitos grudados: corta na largura de um digito, no vale mais fraco
    separados = []
    for x0, x1 in blocos:
        bw = x1 - x0 + 1
        partes = max(1, _arredondar(bw / (0.78 * alt_digito)))
        if partes == 1 and bw > alt_digito:
            # um "1" e estreito: "71" grudado pelo traco de cima fica com
            # menos de 2 larguras de digito. Corta no vale bem fundo do meio,
            # se o que liga os dois esta so no alto (o traco do 7; num 9 ou
            # num 0 o vale fica no meio da altura)
            somas = m[:, x0:x1 + 1].sum(axis=0)
            meio = range(3, bw - 3)
            if len(meio):
                vale = min(meio, key=lambda i: int(somas[i]))
                ys = np.nonzero(m[:, x0:x1 + 1].any(axis=1))[0]
                yv = np.nonzero(m[:, x0 + vale])[0]
                no_alto = len(yv) and yv.max() < ys[0] + 0.35 * (ys[-1] - ys[0] + 1)
                if no_alto and somas[vale] <= 0.25 * somas.max():
                    separados.append((x0, x0 + vale - 1))
                    separados.append((x0 + vale + 1, x1))
                    continue
        comeco = x0
        for k in range(1, partes):
            alvo = _arredondar(x0 + bw * k / partes)
            janela = range(max(comeco + 2, alvo - 2), min(x1 - 1, alvo + 3))
            corte = min(janela, key=lambda x: int(m[:, x].sum())) if len(janela) else alvo
            separados.append((comeco, corte - 1))
            comeco = corte + 1
        separados.append((comeco, x1))
    m_max = a.max(axis=2).astype(np.float64)
    v = np.clip((m_max - 140) / 115, 0, 1).astype(np.float32).astype(np.float64)
    glifos = []
    for x0, x1 in separados:
        yy = np.nonzero(m[:, x0:x1 + 1].any(axis=1))[0]
        if x1 < x0 or not len(yy):
            continue                          # sobra vazia de um corte
        c = {"x0": x0, "x1": x1, "y0": int(yy[0]), "y1": int(yy[-1]),
             "maxv": float(v[yy[0]:yy[-1] + 1, x0:x1 + 1].max())}
        glifos.append(_caracteristicas(v, c))
    return glifos


def recorte_da_fonte(tela, fonte):
    """A area da fonte, na escala de 1920x1080, de um print 16:9 inteiro."""
    area = FONTES[fonte]["area"]
    x1, y1, x2, y2 = area
    return para_1080(tela.crop(escalar_caixa(area, *tela.size)), (x2 - x1, y2 - y1))


# o Level Chaser (os nomes de antes)
def ler_nivel_chaser(rgb):
    return ler_numero(rgb, "nivel")


def glifos_do_nivel(rgb):
    return glifos_da_fonte(rgb, "nivel")


def recorte_do_nivel(tela):
    return recorte_da_fonte(tela, "nivel")
