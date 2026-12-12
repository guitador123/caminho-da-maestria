# -*- coding: utf-8 -*-
"""
Qual personagem esta sendo jogado (sobreposicao, Fase 3, 11/12).

O jogo mostra o icone do personagem num circulo no canto inferior esquerdo
(em 1920x1080: centro ~ (42, 1046)). Esse icone e SEMPRE o mesmo desenho
para cada personagem, entao basta compara-lo com icones guardados:

- os que vem com o app (assets/hud/<nome>.png, tirados de prints reais)
- os ensinados neste PC ("Estou jogando com ..." no painel), em
  %LOCALAPPDATA%\\Caminho da Maestria\\icones_hud\\<nome>.png

Os icones do PERFIL do app nao servem: foram tratados (fundo removido,
clareados, recortados cada um de um jeito) e nao batem com o do jogo.

So o miolo do circulo e comparado: o selo (canto de cima a esquerda) e a
bolinha vermelha de aviso (canto de cima a direita) mudam e ficam de fora.
"""

import os

import numpy as np
from PIL import Image

# o recorte guardado/comparado, em coordenadas da tela 1920x1080
CAIXA = (22, 1026, 62, 1066)          # 40 x 40, dentro do anel do circulo
CENTRO = (20, 20)                     # dentro da CAIXA
RAIO = 19
# ate aqui de diferenca media (por pixel, 0-255) ainda e o mesmo icone
LIMITE = 28.0
# e o 2o colocado precisa ficar bem atras (em proporcao e em distancia)
FOLGA = 1.6
FOLGA_MINIMA = 8.0


def _mascara():
    yy, xx = np.mgrid[0:CAIXA[3] - CAIXA[1], 0:CAIXA[2] - CAIXA[0]]
    dentro = (xx - CENTRO[0]) ** 2 + (yy - CENTRO[1]) ** 2 <= RAIO ** 2
    x_tela, y_tela = xx + CAIXA[0], yy + CAIXA[1]
    selo = (x_tela < 29) & (y_tela < 1044)
    aviso = (x_tela > 54) & (y_tela < 1034)
    return dentro & ~selo & ~aviso


MASCARA = _mascara()


def caixa_na_tela(jogo):
    """(x1, y1, x2, y2) do recorte na tela, em qualquer resolucao 16:9 (o
    icone fica no mesmo lugar na proporcao; o recorte e depois levado para
    40x40, a escala de 1920x1080). Outra proporcao: None."""
    import leitor_status
    if jogo is None or not leitor_status.eh_16_9(*jogo[2:]):
        return None
    gx, gy, gw, gh = jogo
    x1, y1, x2, y2 = leitor_status.escalar_caixa(CAIXA, gw, gh)
    return gx + x1, gy + y1, gx + x2, gy + y2


# o anel claro do circulo no print 1920x1080: centro e raio
CENTRO_DO_ANEL = (42.0, 1046.5)
RAIO_DO_ANEL = 27.0


def achar_anel(imagem):
    """(cx, cy, r) do anel claro (cinza-claro, pouca cor) do circulo do
    icone num recorte pequeno. Para a ferramenta de extrair icones."""
    a = np.asarray(imagem.convert("RGB")).astype(float)
    claro = (a.min(axis=2) > 150) & ((a.max(axis=2) - a.min(axis=2)) < 60)
    h, w = claro.shape
    angulos = np.radians(np.arange(0, 360, 4))
    cos, sen = np.cos(angulos), np.sin(angulos)

    def fracao(cx, cy, r):
        xs = np.clip(np.round(cx + r * cos).astype(int), 0, w - 1)
        ys = np.clip(np.round(cy + r * sen).astype(int), 0, h - 1)
        return float(claro[ys, xs].mean())

    def nota(cx, cy, r):
        # o anel e claro e logo por fora dele vem o fundo escuro da
        # interface: assim uma faixa clara (a barra do topo) nao passa por
        # anel. (Por dentro nao da para usar: o cabelo do Zero e claro.)
        return fracao(cx, cy, r) - fracao(cx, cy, r * 1.15 + 1)

    melhor = (-1.0, None)
    # (o circulo ocupa boa parte de um recorte do icone)
    for r in np.arange(max(10, min(w, h) * 0.2), min(w, h) / 2 + 0.1, 1.0):   # grosso
        for cy in np.arange(r, h - r + 0.1, 1.0):
            for cx in np.arange(r, w - r + 0.1, 1.0):
                v = nota(cx, cy, r)
                if v > melhor[0]:
                    melhor = (v, (cx, cy, r))
    v, (cx0, cy0, r0) = melhor
    for r in np.arange(r0 - 1, r0 + 1.01, 0.5):                 # fino
        for cy in np.arange(cy0 - 1, cy0 + 1.01, 0.5):
            for cx in np.arange(cx0 - 1, cx0 + 1.01, 0.5):
                nv = nota(cx, cy, r)
                if nv > v:
                    v, (cx0, cy0, r0) = nv, (cx, cy, r)
    return (cx0, cy0, r0) if v >= 0.45 else None


def recorte_de_um_icone(imagem):
    """O recorte 40x40 (escala de 1080) a partir de um print SO do icone do
    canto, em qualquer tamanho: acha o anel e encaixa a CAIXA nele."""
    from PIL import Image as _Image
    anel = achar_anel(imagem)
    if anel is None:
        return None
    cx, cy, r = anel
    escala = RAIO_DO_ANEL / r
    if abs(escala - 1) > 0.02:
        imagem = imagem.resize((round(imagem.width * escala), round(imagem.height * escala)),
                               _Image.LANCZOS)
        cx, cy = cx * escala, cy * escala
    dx, dy = cx - CENTRO_DO_ANEL[0], cy - CENTRO_DO_ANEL[1]
    x1, y1, x2, y2 = CAIXA
    caixa = (round(x1 + dx), round(y1 + dy), round(x2 + dx), round(y2 + dy))
    if caixa[0] < 0 or caixa[1] < 0 or caixa[2] > imagem.width or caixa[3] > imagem.height:
        return None
    return np.asarray(imagem.convert("RGB").crop(caixa))


def recorte_do_print(rgb_tela_cheia):
    """O recorte do icone a partir de um print inteiro 1920x1080."""
    x1, y1, x2, y2 = CAIXA
    return np.asarray(rgb_tela_cheia)[y1:y2, x1:x2, :3]


def _pastas():
    from caminhos import assets_dir
    app = os.path.join(assets_dir(), "assets", "hud")
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    pc = os.path.join(base, "Caminho da Maestria", "icones_hud")
    return app, pc


_CACHE = {"marca": None, "icones": {}}


def _marca_das_pastas():
    marca = []
    for pasta in _pastas():
        try:
            marca.append((pasta, os.stat(pasta).st_mtime_ns, len(os.listdir(pasta))))
        except OSError:
            marca.append((pasta, None, 0))
    return tuple(marca)


def icones_guardados():
    """{nome: recorte} (os ensinados neste PC valem por cima dos do app).
    Fica em memoria; so rele quando as pastas mudam."""
    marca = _marca_das_pastas()
    if marca == _CACHE["marca"]:
        return _CACHE["icones"]
    guardados = {}
    for pasta in _pastas():
        if not os.path.isdir(pasta):
            continue
        for arq in sorted(os.listdir(pasta)):
            if not arq.lower().endswith(".png"):
                continue
            try:
                img = np.asarray(Image.open(os.path.join(pasta, arq)).convert("RGB"))
            except Exception:
                continue
            if img.shape[:2] == MASCARA.shape:
                guardados[os.path.splitext(arq)[0].capitalize()] = img
    _CACHE.update(marca=marca, icones=guardados)
    return guardados


def ensinar(nome, recorte):
    """Guarda o icone do jogo para este personagem (neste PC)."""
    pasta = _pastas()[1]
    os.makedirs(pasta, exist_ok=True)
    Image.fromarray(np.asarray(recorte, dtype=np.uint8)).save(
        os.path.join(pasta, f"{str(nome).lower()}.png"))
    _CACHE["marca"] = None                   # rele na proxima


def diferenca(a, b):
    a = np.asarray(a, dtype=np.float64)[MASCARA]
    b = np.asarray(b, dtype=np.float64)[MASCARA]
    return float(np.abs(a - b).mean())


def identificar(recorte, guardados=None):
    """O personagem do icone, ou None se nao reconheceu com seguranca."""
    guardados = icones_guardados() if guardados is None else guardados
    if not guardados:
        return None
    notas = sorted((diferenca(recorte, img), nome) for nome, img in guardados.items())
    melhor, nome = notas[0]
    if melhor > LIMITE:
        return None
    if len(notas) > 1:
        segundo = notas[1][0]
        if segundo < melhor * FOLGA or segundo - melhor < FOLGA_MINIMA:
            return None
    return nome
