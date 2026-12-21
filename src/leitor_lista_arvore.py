"""Leitor da lista da direita da tela da arvore do Despertar (fase 2).

Modulo puro (numpy, sem Tk). A lista fica num painel escuro em x ~1472-1910
(na escala 1920x1080), numa grade fixa de linhas (passo de 76/3 px):

    [Nucleo Principal]          <- linha 0
    <icone> Ataque + 50         <- um por principal desbloqueado
    (linha vazia)
    [Nucleo de Apoio]
    <icone> Ataque Especial + 632
    <icone> Ataques pelas costas aumentam em 1.08%   (dano_costas, sem "+")

- ler_lista(rgb): (valores dos principais, [(assinatura, valor), ...] dos
  apoios). A assinatura e a imagem (tinta) do nome do status.
- classificar_status(assinatura, lista): a chave do status entre os 8 da
  lista (A/B/C), ou None se nenhum for parecido o bastante.
- ler_apoios(rgb, listas_das_linhas): [(status ou None, valor ou None)].

Como reconhece qualquer um dos 24 status: tools/calibrar_lista_arvore.py
recorta dos prints (tests/dados/arvore) a imagem de cada letra da fonte da
lista e grava src/modelos_lista_arvore.json. O leitor monta com esses glifos
a imagem de cada nome, como o jogo escreve, e compara com a linha.
"""
import json
import os
import re

import numpy as np

import arvore_despertar

# ------------------------------------------------------------- a grade --
Y_PRIMEIRA = 353            # topo das maiusculas da linha 0 ("[Nucleo Principal]")
PASSO = 76 / 3              # 25,33 px entre linhas
TOTAL_LINHAS = 25           # 9 principais + vazia + cabecalho + 13 apoios + cabecalho
ACIMA, ALTURA = 5, 21       # faixa da linha: topo-5 .. topo+15 (acentos e "p", "q", "ç")
X_CABECALHO = 1466          # o "[" do cabecalho fica em x ~1473
X_ICONE = (1475, 1490)      # o losango colorido antes de cada linha
X_TEXTO = 1491              # o texto das linhas comeca em x ~1493
X_FIM = 1912
_TINTA_MIN, _TINTA_MAX = 110, 230      # canal mais escuro: fundo <= ~130, letra 255
_LINHA_MIN = 25             # tinta minima (soma) para a linha nao estar vazia


def tinta(rgb):
    """0..1: quanto cada pixel e letra branca (o menor canal, normalizado)."""
    v = np.asarray(rgb)[..., :3].min(axis=2).astype(np.float64)
    return np.clip((v - _TINTA_MIN) / (_TINTA_MAX - _TINTA_MIN), 0, 1)


def topo(k):
    return Y_PRIMEIRA + int(round(k * PASSO))


def faixa(t, k, x0=X_TEXTO, x1=X_FIM):
    """A faixa (ALTURA x largura) de tinta da k-esima linha da grade."""
    y = topo(k) - ACIMA
    if y < 0 or y + ALTURA > t.shape[0]:
        return None
    return t[y:y + ALTURA, x0:x1]


def linhas_da_lista(rgb):
    """As faixas de tinta das linhas: (principais, apoios), cada uma uma
    lista de arrays (ALTURA x largura, a partir de X_TEXTO). Sem a lista na
    tela (ou fora do formato esperado): ([], [])."""
    t = tinta(rgb)
    ks_p, ks_a = _linhas_da_grade(t)
    return [faixa(t, k) for k in ks_p], [faixa(t, k) for k in ks_a]


def _linhas_da_grade(t):
    """Os indices k (na grade) das linhas de principal e das de apoio."""
    if t.shape[0] < 1080 or t.shape[1] < X_FIM:
        return [], []
    cheias = []
    for k in range(TOTAL_LINHAS):
        f = faixa(t, k, X_CABECALHO)
        cheias.append(f is not None and float((f > 0.5).sum()) >= _LINHA_MIN)

    def cabecalho(k):
        # o "[" em x ~1473; as linhas tem o icone a partir de 1476
        f = faixa(t, k, X_CABECALHO, X_ICONE[0])
        return f is not None and float((f > 0.5).sum()) >= 6

    if not cheias[0] or not cabecalho(0):
        return [], []
    principais, k = [], 1
    while k < TOTAL_LINHAS and cheias[k]:
        principais.append(k)
        k += 1
    apoios = []
    k += 1                  # a linha vazia
    if k < TOTAL_LINHAS and cheias[k] and cabecalho(k):
        k += 1
        while k < TOTAL_LINHAS and cheias[k]:
            apoios.append(k)
            k += 1
    return principais, apoios


# --------------------------------------------- cor do icone das linhas --
# Cada linha de apoio comeca com um losango pequeno da cor do nucleo
# (claro, quase pastel). Ele confere a cor lida na borda do losango da
# arvore: o cursor do jogo (seta roxa + mascote) parado em cima de um
# nucleo muda a cor da borda, mas nao a do icone (e vice-versa).
# Medido nos 7 prints (e neles reduzidos a 1366x768): mediana dos pixels
# claros (canal maximo >= 120) no losango de raio 5 em volta de
# (1481, topo + 5):
#   comum     s 0,04..0,11  v 0,65..0,73
#   raro      h 228..232    s 0,19..0,22
#   epico     h 39..54      s 0,23..0,34
#   lendario  h 255..267    s 0,20..0,25
#   ancestral h 339..342    s 0,39..0,41
# (v de todos 0,65..0,82). Fora disso (o branco ou o roxo forte do cursor,
# fundo escuro): None.
X_CENTRO_ICONE, DY_CENTRO_ICONE, R_ICONE = 1481, 5, 5
_ICONE_OFFSETS = [(dx, dy) for dy in range(-R_ICONE, R_ICONE + 1)
                  for dx in range(-R_ICONE, R_ICONE + 1) if abs(dx) + abs(dy) <= R_ICONE]
_ICONE_CLARO = 120
_ICONE_MIN_CLAROS = 30          # de 61 (nos prints >= 42)
_ICONE_MIN_CLAROS_AO_VIVO = 8   # o icone nitido da captura ao vivo tem menos
_ICONE_V = (0.55, 0.90)
_ICONE_S_COMUM = 0.17          # ao vivo o comum chega a 0,15
_ICONE_S = (0.17, 0.70)            # ao vivo o ancestral chega a 0,55 (nos JPG 0,39..0,41)
_ICONE_MATIZ = {"epico": 46, "raro": 230, "lendario": 261, "ancestral": 340}
_ICONE_MATIZ_MAX = 12
# dos pixels claros, um a um: ao menos 40% com a cor da mediana (nos
# prints >= 52%; o resto e "sem cor" ou cinza: o degrade e a beira do
# icone) e no maximo 20% com outra raridade colorida (nos prints <= 2%;
# o cinza nao conta, a beira do icone e cinza em qualquer cor)
_ICONE_CONCORDA = 0.4
_ICONE_OUTRAS = 0.2


def _classificar_icone(rgb):
    import colorsys
    r, g, b = (max(0, min(255, float(c))) / 255 for c in rgb)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if not _ICONE_V[0] <= v <= _ICONE_V[1]:
        return None
    if s < _ICONE_S_COMUM:
        return "comum"
    if not _ICONE_S[0] <= s <= _ICONE_S[1]:
        return None
    h *= 360
    melhor, distancia = None, None
    for chave, matiz in _ICONE_MATIZ.items():
        d = abs(h - matiz) % 360
        d = min(d, 360 - d)
        if distancia is None or d < distancia:
            melhor, distancia = chave, d
    return melhor if distancia <= _ICONE_MATIZ_MAX else None


def cor_do_icone(rgb, k):
    """A raridade do icone da k-esima linha da grade, ou None."""
    return cor_do_icone_na_altura(rgb, topo(k) + DY_CENTRO_ICONE)


def rgb_do_icone_na_altura(rgb, y_centro):
    """A cor (r, g, b) mediana dos pixels claros do icone na altura y_centro
    (para o diagnostico e a calibracao), ou None."""
    rgb = np.asarray(rgb)
    y0, x0 = int(round(y_centro)), X_CENTRO_ICONE
    if y0 - R_ICONE < 0 or y0 + R_ICONE >= rgb.shape[0] or x0 + R_ICONE >= rgb.shape[1]:
        return None
    pts = np.array([rgb[y0 + dy, x0 + dx, :3] for dx, dy in _ICONE_OFFSETS], dtype=float)
    claros = pts[pts.max(axis=1) >= _ICONE_CLARO]
    if len(claros) == 0:
        return None
    return tuple(int(c) for c in np.median(claros, axis=0))


def cor_do_icone_na_altura(rgb, y_centro):
    """A raridade do icone na altura y_centro (em px da tela 1080), ou None."""
    y0, x0 = int(round(y_centro)), X_CENTRO_ICONE
    if y0 - R_ICONE < 0 or y0 + R_ICONE >= rgb.shape[0] or x0 + R_ICONE >= rgb.shape[1]:
        return None
    pts = np.array([rgb[y0 + dy, x0 + dx, :3] for dx, dy in _ICONE_OFFSETS], dtype=float)
    claros = pts[pts.max(axis=1) >= _ICONE_CLARO]
    if len(claros) < _ICONE_MIN_CLAROS_AO_VIVO:
        return None
    # so a mediana: na captura ao vivo (sem o borrado do JPG) os pixels do
    # icone variam muito um a um e a conferencia pixel a pixel recusava
    # todos (21/12, diagnostico da 2.7.3). O cursor continua barrado porque a
    # cor so vale se a borda do losango na arvore disser a mesma
    return _classificar_icone(np.median(claros, axis=0))


def cores_dos_icones(rgb):
    """A cor do icone de cada linha de apoio, na ordem da tela (None = sem
    certeza)."""
    rgb = np.asarray(rgb)
    _p, ks = _linhas_da_grade(tinta(rgb))
    return [cor_do_icone(rgb, k) for k in ks]


# ------------------------------------------------------------ modelos --
_MODELOS = None


def _arquivo_de_dados(nome):
    arq = os.path.join(os.path.dirname(os.path.abspath(__file__)), nome)
    if not os.path.exists(arq):
        import caminhos
        arq = os.path.join(caminhos.assets_dir(), "assets", nome)
    return arq


def modelos():
    """{"espaco": avanco, "espaco_mais": avanco do espaco em volta do "+",
    "glifos": {car: (avanco, esq, imagem da tinta)}} do JSON."""
    global _MODELOS
    if _MODELOS is None:
        with open(_arquivo_de_dados("modelos_lista_arvore.json"), encoding="utf-8") as f:
            dados = json.load(f)
        glifos = {c: (float(g["avanco"]), float(g["esq"]),
                      np.array(g["img"], dtype=np.float64))
                  for c, g in dados["glifos"].items()}
        _MODELOS_VALOR.clear()
        _MODELOS = {"espaco": float(dados["espaco"]),
                    "espaco_mais": float(dados["espaco_mais"]), "glifos": glifos}
        _NOMES.clear()
    return _MODELOS


def desenhar(texto, deslocamento=0.0):
    """A faixa de tinta (ALTURA x largura) do texto montado com os glifos
    da fonte da lista, como o jogo escreve (avanco fracionario de cada
    letra). Letra sem glifo: KeyError."""
    m = modelos()
    texto = texto.replace(" + ", "\t+\t")     # o "+" tem espacos mais largos
    espacos = {" ": m["espaco"], "\t": m["espaco_mais"]}
    largura = int(np.ceil(deslocamento + sum(
        espacos[c] if c in espacos else m["glifos"][c][0] for c in texto))) + 24
    tela = np.zeros((ALTURA, largura))
    x = deslocamento
    for c in texto:
        if c in espacos:
            x += espacos[c]
            continue
        avanco, esq, img = m["glifos"][c]
        inteiro = int(np.floor(x + esq))
        frac = x + esq - inteiro
        w = img.shape[1]
        # desliza "frac" de pixel para a direita (interpolacao linear)
        movida = np.zeros((ALTURA, w + 1))
        movida[:, :w] += (1 - frac) * img
        movida[:, 1:] += frac * img
        tela[:, inteiro:inteiro + w + 1] = np.maximum(tela[:, inteiro:inteiro + w + 1], movida)
        x += avanco
    return tela


# --------------------------------------------------------- uma linha --
_GAP_PALAVRA = 4            # espaco entre palavras: >= 4 colunas sem tinta
_GAP_MAIS = 6               # em volta do "+": 7-8
_CORTE = 0.35               # coluna com tinta (max) acima disso
_CORTE_PALAVRA = 0.5        # para separar as palavras


def _blocos(f, corte=_CORTE):
    """Trechos de colunas com tinta: [(x0, x1)] inclusivos."""
    tem = f.max(axis=0) > corte
    saida, ini = [], None
    for x, t in enumerate(list(tem) + [False]):
        if t and ini is None:
            ini = x
        elif not t and ini is not None:
            saida.append((ini, x - 1))
            ini = None
    return saida


def _parecenca(a, b):
    """Correlacao (Pearson) entre duas imagens do mesmo tamanho."""
    a = a - a.mean()
    b = b - b.mean()
    den = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / den) if den > 1e-9 else 0.0


def _suavizar(img):
    """Borra 1 px em x e y (tolera meio pixel de diferenca e o JPG)."""
    p = np.pad(img, 1, mode="constant")
    x = (p[:, :-2] + 2 * p[:, 1:-1] + p[:, 2:]) / 4
    return (x[:-2] + 2 * x[1:-1] + x[2:]) / 4


def _na_largura(img, largura):
    """A imagem esticada/encolhida (interpolacao linear) para `largura`."""
    w = img.shape[1]
    if w == largura:
        return img
    xs = np.linspace(0, w - 1, largura)
    i0 = np.floor(xs).astype(int)
    i1 = np.minimum(i0 + 1, w - 1)
    f = xs - i0
    return img[:, i0] * (1 - f) + img[:, i1] * f


def _aparar(img, corte=_CORTE):
    """Corta as colunas sem tinta das pontas."""
    cols = np.nonzero(img.max(axis=0) > corte)[0]
    if not len(cols):
        return img[:, :0]
    return img[:, cols[0]:cols[-1] + 1]


def comparar(a, b, folga_y=2):
    """Parecenca de duas faixas de tinta ja aparadas: b vai para a largura
    de a; vale a melhor de folga_y px para cima/baixo."""
    b = _na_largura(b, a.shape[1])
    sa = _suavizar(a)
    melhor = -1.0
    for dy in range(-folga_y, folga_y + 1):
        sb = _suavizar(np.roll(b, dy, axis=0))
        melhor = max(melhor, _parecenca(sa, sb))
    return melhor


# ------------------------------------------------------------- valor --
_VALOR = "0123456789.%"
_NOTA_GLIFO = 0.7           # cada digito lido tem que ter ao menos isso
# e o 2o caractere (outro, na janela a ate 1 px) nao pode passar dele.
# Medido nos 7 prints em 1080 e reduzidos a 1280..2560 e de volta: leitura
# certa tem folga >= +0,008; as erradas (o "0" lido "6" em 1366) ficam em
# -0,14..-0,16 (o "0" deslocado 1 px casa melhor que o "6" escolhido).
_MARGEM_GLIFO = 0.0
_VALOR_MAX_CARS = 7         # "2000" ou "27.00%"
_MODELOS_VALOR = []


def _modelos_do_valor():
    """[(car, largura, modelo achatado e normalizado)] dos glifos do valor,
    cada um tambem 1 px mais estreito e mais largo."""
    if not _MODELOS_VALOR:
        glifos = modelos()["glifos"]
        for c in _VALOR:
            img = _aparar(glifos[c][2])
            w = img.shape[1]
            for largura in sorted({max(2, w - 1), w, w + 1}):
                m = _na_largura(img, largura)
                m = m - m.mean()
                _MODELOS_VALOR.append((c, largura, m / (np.sqrt((m * m).sum()) or 1.0)))
    return _MODELOS_VALOR


def _linha_do_ponto():
    """A primeira linha (na faixa) com tinta do ponto decimal."""
    ponto = modelos()["glifos"]["."][2]
    return int(np.nonzero(ponto.max(axis=1) > _CORTE)[0][0])


def _notas_das_janelas(f, largura, modelo):
    """Correlacao do modelo com cada janela de `largura` colunas de f (a
    melhor de 1 px para cima/baixo): array (W - largura + 1,)."""
    melhor = None
    for dy in (-1, 0, 1):
        g = np.roll(f, dy, axis=0)
        jan = np.lib.stride_tricks.sliding_window_view(g, largura, axis=1)
        jan = jan.transpose(1, 0, 2).reshape(jan.shape[1], -1)
        jan = jan - jan.mean(axis=1, keepdims=True)
        norma = np.sqrt((jan * jan).sum(axis=1))
        nota = (jan @ modelo.ravel()) / np.where(norma > 1e-9, norma, np.inf)
        melhor = nota if melhor is None else np.maximum(melhor, nota)
    return melhor


def _glifos_do_valor(f):
    """[(car, nota, nota do melhor outro car na mesma janela)] do valor na
    faixa f ja aparada, ou None. Os digitos as vezes se encostam: a leitura
    escolhe os cortes e os glifos juntos (programacao dinamica), cada glifo
    o mais parecido com um modelo; colunas quase vazias podem ficar de fora."""
    W = f.shape[1]
    if W == 0:
        return None
    vazia = f.max(axis=0) < 0.5
    ganho = np.full(W + 1, -np.inf)
    ganho[0] = 0.0
    volta = [None] * (W + 1)
    janelas = []
    for c, w, m in _modelos_do_valor():
        if w > W:
            continue
        notas = _notas_das_janelas(f, w, m)
        if c == ".":
            # o ponto: so tinta nas linhas de baixo, e solto de ao menos um
            # lado (senao e a beira de um digito, como a base do "2")
            linha = _linha_do_ponto()
            acima = f[:linha - 1].max(axis=0)
            alto = np.lib.stride_tricks.sliding_window_view(acima, w).max(axis=1)
            baixo = np.pad(f[linha:].max(axis=0), 1)        # com 0 nas pontas
            n = len(notas)
            solto = np.minimum(baixo[:n], baixo[w + 1:w + 1 + n]) < 0.5
            notas = np.where((alto < _CORTE) & solto, notas, -1.0)
        janelas.append((c, w, notas))
    for x in range(1, W + 1):
        if vazia[x - 1] and ganho[x - 1] > ganho[x]:
            ganho[x], volta[x] = ganho[x - 1], (x - 1, None, None)
        for c, w, notas in janelas:
            ini = x - w
            if ini < 0 or ganho[ini] == -np.inf:
                continue
            nota = notas[ini]
            g = ganho[ini] + (nota - 0.5) * w
            if g > ganho[x]:
                ganho[x], volta[x] = g, (ini, c, nota)
    if ganho[W] == -np.inf:
        return None
    glifos, x = [], W
    while x > 0:
        ini, c, nota = volta[x]
        if c is not None:
            glifos.insert(0, (c, float(nota), _rival(janelas, c, ini, x)))
        x = ini
    return glifos


def _rival(janelas, c, ini, fim):
    """A melhor nota de outro caractere (nao c) numa janela quase igual a
    [ini, fim) (comeco e fim a ate 1 px)."""
    melhor = -1.0
    for c2, w2, notas in janelas:
        if c2 == c:
            continue
        for s in (ini - 1, ini, ini + 1):
            if 0 <= s < len(notas) and abs(s + w2 - fim) <= 1:
                melhor = max(melhor, float(notas[s]))
    return melhor


def _ler_valor(f):
    """(texto, numero) do valor (digitos, "." e "%") na faixa f ja aparada,
    ou (None, None). Cada glifo lido precisa de nota >= _NOTA_GLIFO e de
    _MARGEM_GLIFO sobre o melhor outro caractere na mesma janela (o "0" e
    o "6" se parecem): valor errado e pior que valor nenhum. A leitura
    repetida 2 vezes da sobreposicao NAO protege disso (a troca "0" x "6"
    e deterministica: sai igual nas 2): as protecoes reais sao esta
    margem >= 0, o formato do valor e o maximo da lista (ler_apoios)."""
    glifos = _glifos_do_valor(f)
    if not glifos:
        return None, None
    for _c, nota, rival in glifos:
        if nota < _NOTA_GLIFO or nota - rival < _MARGEM_GLIFO:
            return None, None
    texto = "".join(c for c, _n, _r in glifos)
    numero = texto[:-1] if texto.endswith("%") else texto
    if (len(texto) > _VALOR_MAX_CARS or not numero or "%" in numero
            or numero.count(".") > 1 or numero.startswith(".") or numero.endswith(".")):
        return None, None
    return texto, float(numero)


def _partes_da_linha(f):
    """(assinatura do nome, texto do valor, valor) de uma faixa de linha.
    O valor e a ultima palavra (glifos a < 4 px um do outro); antes dele vem
    o "+" (entre espacos de 6+ px) ou, no dano_costas, so um espaco. As
    palavras saem das colunas com tinta >= 0.5 (o JPG suja os espacos)."""
    blocos = _blocos(f, _CORTE_PALAVRA)
    if not blocos:
        return None, None, None
    fim = len(blocos) - 1
    ini = fim
    while ini > 0 and blocos[ini][0] - blocos[ini - 1][1] - 1 < _GAP_PALAVRA:
        ini -= 1
    texto, valor = _ler_valor(_recorte(f, blocos, ini, fim))
    nome_fim = ini - 1
    if (nome_fim >= 1 and blocos[ini][0] - blocos[nome_fim][1] - 1 >= _GAP_MAIS
            and blocos[nome_fim][0] - blocos[nome_fim - 1][1] - 1 >= _GAP_MAIS
            and _e_mais(_recorte(f, blocos, nome_fim, nome_fim))):
        nome_fim -= 1
    if nome_fim < 0:
        return None, texto, valor
    return _recorte(f, blocos, 0, nome_fim), texto, valor


def _recorte(f, blocos, i, j):
    """As colunas dos blocos i..j, com 2 px de folga (a beira clara das
    letras) sem chegar nos blocos vizinhos."""
    x0 = max(blocos[i][0] - 2, blocos[i - 1][1] + 1 if i > 0 else 0)
    x1 = min(blocos[j][1] + 2, blocos[j + 1][0] - 1 if j + 1 < len(blocos) else f.shape[1] - 1)
    return _aparar(f[:, x0:x1 + 1])


def _e_mais(img):
    mais = _aparar(modelos()["glifos"]["+"][2])
    return abs(img.shape[1] - mais.shape[1]) <= 2 and comparar(img, mais, 1) >= 0.7


# ------------------------------------------------------- os 24 nomes --
def nome_na_tela(chave):
    """Como o jogo escreve o status na lista (o dano_costas e uma frase)."""
    if chave == "dano_costas":
        return "Ataques pelas costas aumentam em"
    return arvore_despertar.nome_status(chave)


_NOMES = {}


def _modelo_do_nome(chave):
    if chave not in _NOMES:
        _NOMES[chave] = _aparar(desenhar(nome_na_tela(chave)))
    return _NOMES[chave]


FOLGA_LARGURA = 0.07        # largura do nome lido x montado: ate 7% (min 3 px)
PARECENCA_MINIMA = 0.80
MARGEM_MINIMA = 0.08        # sobre o 2o colocado


def notas_dos_status(assinatura, lista):
    """[(nota, chave)] dos 8 status da lista, da maior para a menor.
    Largura muito diferente: nota -1."""
    a = _aparar(np.asarray(assinatura, dtype=np.float64))
    notas = []
    for item in arvore_despertar.LISTAS[lista]:
        chave = item[0]
        modelo = _modelo_do_nome(chave)
        w = modelo.shape[1]
        if a.shape[1] == 0 or abs(a.shape[1] - w) > max(3, FOLGA_LARGURA * w):
            notas.append((-1.0, chave))
        else:
            notas.append((comparar(a, modelo), chave))
    return sorted(notas, reverse=True)


def classificar_status(assinatura, lista):
    """A chave do status da linha entre os 8 da lista ("A", "B" ou "C"), ou
    None se nenhum for parecido o bastante (ou se dois empatarem)."""
    if assinatura is None or lista not in arvore_despertar.LISTAS:
        return None
    notas = notas_dos_status(assinatura, lista)
    (n1, chave), (n2, _) = notas[0], notas[1]
    if n1 < PARECENCA_MINIMA or n1 - n2 < MARGEM_MINIMA:
        return None
    return chave


# ------------------------------------------------------------ leitura --
def _ler(rgb):
    """([(texto, valor)] dos principais, [(assinatura, texto, valor)] dos
    apoios); texto = o valor como esta na tela (com "%" se tiver)."""
    principais, apoios = linhas_da_lista(np.asarray(rgb))
    p = [_partes_da_linha(f)[1:] for f in principais]
    return p, [_partes_da_linha(f) for f in apoios]


# o que um nucleo principal pode dar ("Ataque + 50" ... "Ataque + 200")
_VALORES_PRINCIPAIS = {50, 75, 100, 150, 200}


def ler_lista(rgb):
    """(valores dos principais, [(assinatura, valor)] dos apoios), na ordem
    da tela. Valor que nao deu para ler (ou principal fora de 50, 75, 100,
    150, 200): None. Sem lista: ([], []). Os valores dos apoios aqui NAO
    sao conferidos (status, formato, maximo): para salvar, use ler_apoios."""
    principais, apoios = _ler(rgb)
    return (valores_principais(principais),
            [(nome, valor) for nome, _texto, valor in apoios])


def valores_principais(principais):
    """Os valores das linhas de principal ja lidas por _ler: None se nao
    deu para ler ou se nao e 50, 75, 100, 150 ou 200."""
    return [v if t and t.isdigit() and v in _VALORES_PRINCIPAIS else None
            for t, v in principais]


# como o jogo escreve o valor: percentual sempre com 2 casas ("2.00%")
_FORMATO_PERCENTUAL = re.compile(r"^\d{1,2}\.\d{2}%$")
_FORMATO_INTEIRO = re.compile(r"^\d+$")


def ler_apoios(rgb, listas_das_linhas):
    """Para cada linha de apoio da tela: (status, valor). A k-esima linha e
    classificada entre os 8 da lista listas_das_linhas[k] (linha sem lista:
    status None). Status sem certeza, valor ilegivel, fora de (0, maximo]
    ou fora do formato do status ("12.34%" nos percentuais, so digitos nos
    outros): (None, None)."""
    return conferir_apoios(_ler(rgb)[1], listas_das_linhas)


def conferir_apoios(apoios, listas_das_linhas):
    """O mesmo que ler_apoios, com as linhas de apoio ja lidas por _ler."""
    saida = []
    for k, (assinatura, texto, valor) in enumerate(apoios):
        lista = listas_das_linhas[k] if k < len(listas_das_linhas) else None
        status = classificar_status(assinatura, lista) if lista else None
        if status is None or valor is None:
            saida.append((None, None))
            continue
        _chave, _nome, _minimo, maximo, percentual = next(
            i for i in arvore_despertar.LISTAS[lista] if i[0] == status)
        formato = _FORMATO_PERCENTUAL if percentual else _FORMATO_INTEIRO
        if not formato.match(texto) or not 0 < valor <= maximo:
            saida.append((None, None))
        else:
            saida.append((status, valor))
    return saida
