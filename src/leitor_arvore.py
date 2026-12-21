"""Leitor da tela "Arvore de Talentos -> Despertar" (sobreposicao, fase 2).

Modulo puro (numpy, sem Tk): recebe a imagem da janela do jogo ja levada a
1920x1080 (leitor_status.para_1080) como array RGB (altura, largura, 3).

- e_tela_da_arvore(rgb): a tela aberta e a da arvore?
- ler_nucleos(rgb): os 22 nucleos (cadeado e cor da borda dos apoios), na
  ordem de arvore_despertar.NUCLEOS.
- ler_lista / ler_apoios / classificar_status: a lista da direita
  (leitor_lista_arvore).

Calibrado nos prints de tests/dados/arvore/ (verdade.json).
"""
import colorsys

import numpy as np

import arvore_despertar
import interpretar_lista
import ocr_windows

# ------------------------------------------------------ posicoes na tela --
# arvore_despertar.posicoes() da o desenho do jogo (x certo, y a partir do
# topo da arvore). Na tela 1920x1080 a arvore comeca _DY px mais abaixo, e
# alguns losangos ficam uns pixels fora do desenho: _AJUSTE (medido nos
# prints, igual em todos).
_DY = 349
_AJUSTE = {
    0: (2, 4), 4: (0, 4), 8: (0, 4), 12: (0, 4),          # principais Despertar
    1: (1, -1), 2: (1, 0), 3: (1, -1),                    # arco HAB -> LV1
    5: (-3, -1), 6: (-4, 0), 7: (-2, -1),                 # arco LV1 -> LV2
    9: (-8, -1), 10: (-8, 0), 11: (-6, -1),               # arco LV2 -> LV3
    13: (0, 2), 15: (0, 2), 17: (0, 2), 19: (0, 2), 21: (0, 2),  # L1..L5
    14: (1, 0), 16: (1, 0), 18: (2, 0), 20: (1, 0),       # apoios Libertacao
}


def centros():
    """Os 22 centros (x, y) inteiros dos losangos na tela 1920x1080."""
    saida = []
    for i, (x, y) in enumerate(arvore_despertar.posicoes()):
        dx, dy = _AJUSTE.get(i, (0, 0))
        saida.append((int(round(x)) + dx, int(round(y)) + _DY + dy))
    return saida


def _e_principal(i):
    return arvore_despertar.NUCLEOS[i]["tipo"] == "principal"


def _janela(rgb, x, y, r):
    """Quadrado (2r+1)^2 em volta de (x, y), em int (sem estourar uint8);
    None se sair da imagem."""
    h, w = rgb.shape[:2]
    if x - r < 0 or y - r < 0 or x + r >= w or y + r >= h:
        return None
    return rgb[y - r:y + r + 1, x - r:x + r + 1].astype(np.int32)


def _faixa(r, perto, longe, eixo_min=None, eixo_max=None):
    """Mascara (2r+1)^2 dos pontos com distancia de losango |dx|+|dy| entre
    perto e longe; eixo_min/eixo_max filtram min(|dx|, |dy|) (longe/perto
    dos vertices)."""
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    d = np.abs(xx) + np.abs(yy)
    m = (d >= perto) & (d <= longe)
    menor = np.minimum(np.abs(xx), np.abs(yy))
    if eixo_min is not None:
        m &= menor >= eixo_min
    if eixo_max is not None:
        m &= menor <= eixo_max
    return m


# --------------------------------------------------------------- cadeado --
# O cadeado e cinza-claro sobre fundo cinza-escuro: quase sem cor. Aberto, o
# miolo tem cor (icone da habilidade nos principais, lilas nos apoios).
# Medida: a media de (max - min) dos canais no miolo (raio ~40% do losango).
# Nos prints: principal aberto >= 63, fechado <= 11; apoio aberto >= 30,
# fechado <= 12.
_MIOLO = {"principal": 18, "apoio": 9}
_COR_MINIMA_ABERTO = {"principal": 20, "apoio": 20}   # o Ai tem LV1/LV3 quase pretos: 30,6


def _aberto(rgb, i, x, y):
    tipo = arvore_despertar.NUCLEOS[i]["tipo"]
    r = _MIOLO[tipo]
    janela = _janela(rgb, x, y, r)
    if janela is None:
        return False
    px = janela[_faixa(r, 0, r)]
    croma = (px.max(axis=1) - px.min(axis=1)).mean()
    return croma >= _COR_MINIMA_ABERTO[tipo]


# ------------------------------------------------------- cor da borda --
# A borda colorida do apoio fica a 32..38 px (|dx|+|dy|) do centro. As
# ligacoes entre nucleos chegam no meio das arestas, entao a amostra fica
# perto dos 4 vertices; dos pixels da faixa vale o 40% mais claro (a borda,
# nao o fundo escuro), e a mediana deles.
_R_BORDA = 40
_MASCARA_BORDA = _faixa(_R_BORDA, 32, 38, eixo_max=10)

# medianas medidas nos prints (tests/dados/arvore)
REFERENCIAS_COR = {
    "comum": (83, 84, 89),
    "raro": (36, 112, 175),
    "epico": (150, 136, 35),
    "lendario": (133, 76, 184),
    "ancestral": (197, 44, 97),
}
_BRILHO_MINIMO = 0.20       # mais escuro que isso: algo cobre a borda
_SATURACAO_COMUM = 0.25     # abaixo: cinza (comum); nos prints <= 0.08 x >= 0.57
_MATIZ_MAXIMO = 25          # graus de distancia ate o matiz da referencia


def _hsv(rgb):
    r, g, b = (max(0, min(255, int(c))) / 255 for c in rgb)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    return h * 360, s, v


_MATIZES = {chave: _hsv(rgb)[0] for chave, rgb in REFERENCIAS_COR.items()
            if chave != "comum"}


def classificar_cor(rgb):
    """Raridade da cor media da borda ('comum'..'ancestral') ou None."""
    h, s, v = _hsv(rgb)
    if v < _BRILHO_MINIMO:
        return None
    if s < _SATURACAO_COMUM:
        return "comum"
    melhor, distancia = None, None
    for chave, matiz in _MATIZES.items():
        d = abs(h - matiz) % 360
        d = min(d, 360 - d)
        if distancia is None or d < distancia:
            melhor, distancia = chave, d
    return melhor if distancia <= _MATIZ_MAXIMO else None


def cor_da_borda(rgb, x, y):
    """Cor (r, g, b) da borda do losango de apoio em (x, y), ou None."""
    janela = _janela(rgb, x, y, _R_BORDA)
    if janela is None:
        return None
    px = janela[_MASCARA_BORDA]
    brilho = px.max(axis=1)
    claros = px[brilho >= np.percentile(brilho, 60)]
    return tuple(int(c) for c in np.median(claros, axis=0))


# ------------------------------------------------------- leitura da arvore --
def ler_nucleos(rgb):
    """Os 22 nucleos: None = cadeado; principal aberto {"apoio": False};
    apoio aberto {"apoio": True, "cor": raridade ou None}."""
    rgb = np.asarray(rgb)
    saida = []
    for i, (x, y) in enumerate(centros()):
        if not _aberto(rgb, i, x, y):
            saida.append(None)
        elif _e_principal(i):
            saida.append({"apoio": False})
        else:
            media = cor_da_borda(rgb, x, y)
            cor = classificar_cor(media) if media is not None else None
            saida.append({"apoio": True, "cor": cor})
    return saida


# ------------------------------------------------------- deteccao da tela --
# Todo losango principal (aberto ou com cadeado) tem uma moldura escura a
# 46..50 px (|dx|+|dy|) do centro, entre o miolo claro (38..42) e o
# enfeite de fora (54..57). Mede-se no meio das arestas (longe das pontas).
# Nos prints: moldura <= 29; miolo - moldura >= 105; fora - moldura >= 9
# (so um caso; os outros >= 20).
_R_TELA = 60
_TELA_MIOLO = _faixa(_R_TELA, 38, 42, eixo_min=10)
_TELA_MOLDURA = _faixa(_R_TELA, 46, 50, eixo_min=10)
_TELA_FORA = _faixa(_R_TELA, 54, 57, eixo_min=10)
_MOLDURA_MAXIMA = 45
_CONTRASTE_MIOLO = 70
_CONTRASTE_FORA = 15
_PRINCIPAIS_MINIMOS = 7     # de 9 (o mouse ou um floco podem cobrir algum)


def _losango_grande(rgb, x, y):
    janela = _janela(rgb, x, y, _R_TELA)
    if janela is None:
        return False
    brilho = janela.max(axis=2)
    miolo = np.median(brilho[_TELA_MIOLO])
    moldura = np.median(brilho[_TELA_MOLDURA])
    fora = np.median(brilho[_TELA_FORA])
    return (moldura <= _MOLDURA_MAXIMA and miolo - moldura >= _CONTRASTE_MIOLO
            and fora - moldura >= _CONTRASTE_FORA)


def e_tela_da_arvore(rgb):
    """True se a imagem (1920x1080) mostra a arvore do Despertar: o losango
    grande dos principais em pelo menos 7 das 9 posicoes."""
    rgb = np.asarray(rgb)
    if rgb.ndim != 3 or rgb.shape[2] < 3:
        return False
    achados = sum(1 for i, (x, y) in enumerate(centros())
                  if _e_principal(i) and _losango_grande(rgb, x, y))
    return achados >= _PRINCIPAIS_MINIMOS


def pode_ser_a_arvore(img):
    """Teste barato num print da janela do jogo (PIL, qualquer tamanho
    16:9), antes de levar a imagem inteira a 1080: so recorta e amplia/
    reduz os 9 quadrados dos losangos principais e faz neles o mesmo teste
    de e_tela_da_arvore."""
    from PIL import Image
    w, h = img.size
    if w <= 0 or h <= 0:
        return False
    sx, sy = w / 1920, h / 1080
    lado = 2 * _R_TELA + 1
    achados = 0
    for i, (x, y) in enumerate(centros()):
        if not _e_principal(i):
            continue
        caixa = (round((x - _R_TELA) * sx), round((y - _R_TELA) * sy),
                 round((x + _R_TELA + 1) * sx), round((y + _R_TELA + 1) * sy))
        if caixa[0] < 0 or caixa[1] < 0 or caixa[2] > w or caixa[3] > h:
            continue
        quadrado = img.crop(caixa).convert("RGB")
        if quadrado.size != (lado, lado):
            quadrado = quadrado.resize((lado, lado), Image.LANCZOS)
        if _losango_grande(np.asarray(quadrado), _R_TELA, _R_TELA):
            achados += 1
    return achados >= _PRINCIPAIS_MINIMOS


# ------------------------------------------------- lista da direita --
# As linhas "[Nucleo Principal]" / "[Nucleo de Apoio]" (valor e nome do
# status): em leitor_lista_arvore.py, para este arquivo nao crescer demais.
from leitor_lista_arvore import classificar_status, ler_apoios, ler_lista  # noqa: E402,F401
import leitor_lista_arvore  # noqa: E402


# ------------------------------------------------ print deslocado --
# A lista e a arvore sao lidas numa grade fixa (calibrada em prints de
# 1920x1080 exatos). Um print que nao e o recorte exato da janela (alguns
# pixels de outra coisa em cima ou de lado) deslocava tudo: a lista nao era
# achada, ou todos os nomes e valores saiam "sem dados". A haste do "[" de
# "[Nucleo Principal]" (2 px de largura, 16 de altura, branca) fica sempre
# no mesmo lugar da interface: medir onde ela esta no print diz o deslocamento.
HASTE_X, HASTE_Y = 1473, 352        # canto de cima da haste, nos prints exatos
_HASTE_ALTURA = (13, 20)            # tamanho aceito da haste (px)
_HASTE_BRANCO = 190                 # canal mais escuro da haste: 217..255
_DESLOC_MAX = 4


def deslocamento(rgb):
    """(dx, dy): quantos px o conteudo do print esta deslocado (direita,
    baixo) em relacao ao recorte exato de 1920x1080, medido pela haste do
    "[" do cabecalho da lista. (0, 0) quando a haste nao aparece (sem a
    lista na tela, ou borrada) ou quando o deslocamento passa de 4 px."""
    rgb = np.asarray(rgb)
    if rgb.ndim != 3 or rgb.shape[0] < 400 or rgb.shape[1] < 1500:
        return 0, 0
    m = _DESLOC_MAX
    y0, y1 = HASTE_Y - m - 2, HASTE_Y + m + 24
    x0, x1 = HASTE_X - m, HASTE_X + m + 1
    branco = rgb[y0:y1, x0:x1, :3].min(axis=2) >= _HASTE_BRANCO
    for coluna in range(branco.shape[1]):        # da esquerda para a direita
        col = branco[:, coluna]
        inicio = None
        for y, v in enumerate(list(col) + [False]):
            if v and inicio is None:
                inicio = y
            elif not v and inicio is not None:
                if _HASTE_ALTURA[0] <= y - inicio <= _HASTE_ALTURA[1]:
                    dx, dy = x0 + coluna - HASTE_X, y0 + inicio - HASTE_Y
                    if abs(dx) <= m and abs(dy) <= m:
                        return dx, dy
                inicio = None
    return 0, 0


def alinhar(rgb):
    """O print levado ao lugar do recorte exato (a haste do "[" no lugar
    dela). Sem deslocamento, devolve o proprio array."""
    rgb = np.asarray(rgb)
    dx, dy = deslocamento(rgb)
    if not dx and not dy:
        return rgb
    h, w = rgb.shape[:2]
    m = _DESLOC_MAX
    p = np.pad(rgb, ((m, m), (m, m), (0, 0)), mode="edge")
    return p[m + dy:m + dy + h, m + dx:m + dx + w]


# ------------------------------------------------- a arvore inteira --
def _valor_do_principal(i):
    """O "Ataque +N" do principal i, como numero."""
    return int(arvore_despertar.NUCLEOS[i]["valor"].split("+")[1])


def cor_conferida(borda, icone):
    """A cor do apoio so vale quando a borda do losango (na arvore) e o
    icone da linha (na lista) dizem a mesma raridade. O cursor do jogo
    (seta roxa + mascote) parado num nucleo, ou em cima do icone, muda uma
    das duas: sem certeza, None (quem salva fica com a cor do app)."""
    return borda if borda is not None and borda == icone else None


CAIXA_DA_LISTA = (1460, 340, 1915, 1005)


def recorte_da_lista(rgb):
    """A PIL.Image do painel da lista (depois de alinhar o print)."""
    from PIL import Image
    x0, y0, x1, y1 = CAIXA_DA_LISTA
    return Image.fromarray(np.asarray(alinhar(rgb))[y0:y1, x0:x1])


def _sem_lista():
    return {"nucleos": None, "sem_lista": True}


def _reler_linha(rgb, y, lista):
    """Rele uma linha de apoio sozinha, ampliada 3x e 4x; (status, valor)
    da primeira que der certo, senao (None, None)."""
    from PIL import Image
    x0, _y0, x1, _y1 = CAIXA_DA_LISTA
    topo = int(round(y)) - 14
    if topo < 0:
        return None, None
    linha = Image.fromarray(np.asarray(rgb)[topo:topo + 28, x0:x1])
    for fator in (1.5, 2.0):            # ler_linhas ainda amplia 2x
        maior = linha.resize((int(linha.width * fator), int(linha.height * fator)),
                             Image.LANCZOS)
        for texto, _y in ocr_windows.ler_linhas(maior) or []:
            status, valor = interpretar_lista.ler_apoio(texto, lista)
            if status is not None and valor is not None:
                return status, valor
    return None, None


def ler_arvore(rgb, linhas=None):
    """A arvore da tela: {"nucleos": 22 posicoes no formato de
    arvore_despertar.ler, "libertacao_aberta": bool}, ou None quando:
    - nao e a tela da arvore (a lista nem e lida: fica barato nas outras
      telas);
    - nenhum nucleo aberto (pode ser outra aba; salvar "tudo travado"
      apagaria a arvore do app);
    - as linhas da lista nao batem com os nucleos abertos (principais e
      apoios em separado): um nucleo ou uma linha coberta pelo mouse ou por
      um floco de neve. Tambem quando o valor lido de um principal nao e o
      daquele nucleo (a ordem nao casou).
    `linhas`: [(texto, y em 1080 ou None, cor da fonte ou None), ...]. Sem
    `linhas`, le pelo OCR do Windows. Lista vazia/ilegivel ou sem o
    cabecalho: {"nucleos": None, "sem_lista": True}.
    Apoio cuja linha nao deu para ler com certeza: status/valor None, com
    a cor da borda (desbloqueado sem dados). A cor so vale se a borda e o
    icone da linha concordam (cor_conferida); senao None, e o nucleo
    continua aberto."""
    rgb = np.asarray(alinhar(rgb))
    if not e_tela_da_arvore(rgb):
        return None
    nucleos = ler_nucleos(rgb)
    abertos_p = [i for i, n in enumerate(nucleos) if n is not None and not n["apoio"]]
    abertos_a = [i for i, n in enumerate(nucleos) if n is not None and n["apoio"]]
    if not abertos_p and not abertos_a:
        return None
    do_ocr = linhas is None
    if linhas is None:
        lidas = ocr_windows.ler_linhas(recorte_da_lista(rgb))
        if not lidas:
            return _sem_lista()
        linhas = [(texto, y + CAIXA_DA_LISTA[1], None) for texto, y in lidas]
    else:
        linhas = list(linhas)
    if not linhas:
        return _sem_lista()
    textos = [t for t, _y, _c in linhas]
    achados = interpretar_lista.indices(textos)
    if achados is None:
        return _sem_lista()
    ips, ias = achados
    if len(ips) != len(abertos_p) or len(ias) != len(abertos_a):
        return None
    for i, idx in zip(abertos_p, ips):
        valor = interpretar_lista.valor_principal(textos[idx])
        if valor is not None and valor != _valor_do_principal(i):
            return None
    saida = [dict(n) if n is not None else None for n in nucleos]
    for i, idx in zip(abertos_a, ias):
        texto, y, cor_fonte = linhas[idx]
        status, valor = interpretar_lista.ler_apoio(
            texto, arvore_despertar.NUCLEOS[i]["lista"])
        if (status is None or valor is None) and do_ocr and y is not None:
            # o OCR as vezes gruda digitos em 2x ("20.71%" lido "20.n%"):
            # rele so essa linha com mais ampliacao
            status, valor = _reler_linha(rgb, y, arvore_despertar.NUCLEOS[i]["lista"])
        if status is None or valor is None:
            status = valor = None
        if cor_fonte is not None:
            cor_linha = cor_fonte
        elif y is not None:
            cor_linha = leitor_lista_arvore.cor_do_icone_na_altura(rgb, y)
        else:
            cor_linha = None
        saida[i] = {"apoio": True, "status": status, "valor": valor,
                    "cor": cor_conferida(nucleos[i].get("cor"), cor_linha)}
    libertacao = any(n is not None
                     for n in saida[arvore_despertar.TOTAL_DESPERTAR:])
    return {"nucleos": saida, "libertacao_aberta": libertacao}
