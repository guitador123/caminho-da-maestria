# -*- coding: utf-8 -*-
"""
A pagina "Evolucao semanal" desenhada como UMA imagem (PIL).

A janela mostra esta imagem e o "Copiar imagem" / "Salvar PNG" exportam
a MESMA imagem: o que se ve e o que se compartilha. O visual segue o do
app (a arte do cenario no topo, paineis de vidro roxos, Segoe UI).

    imagem = montar(semanas, atual, destaque=date(2026, 11, 25),
                    nick="Fulano", versao="1.0.1")

`semanas` sao as fotos do banco (historico.de_historico) e `atual` a
semana parcial da tela (historico.da_tela). Os numeros vem de
historico.py; aqui e so desenho.
"""

import os
from datetime import datetime

from PIL import Image, ImageDraw, ImageFont

import caminhos
import historico as h
import tema_visual as tv
from registro import falha

LARGURA = 1080
MARGEM = 48
VAO = 20

FUNDO = (22, 17, 43)
TEXTO = (255, 255, 255)
SUAVE = (184, 178, 206)
APAGADO = (122, 114, 152)
ROXO = (139, 92, 246)
LILAS = (196, 181, 253)
VERDE = (52, 211, 153)
VERMELHO = (251, 113, 133)
AMARELO = (245, 196, 81)
LARANJA = (251, 146, 60)          # o Level Chaser
CIANO = (56, 189, 248)            # a colecao de cartas
GRADE = (61, 52, 96)
VIDRO = (27, 18, 50)              # a cor dos paineis (contorno dos numeros)
# uma cor fixa por desafio, conferidas para daltonismo no fundo dos paineis
CORES_DESAFIOS = {
    "void4": (51, 140, 237), "altardarunha": (231, 102, 36),
    "caminhoabissal": (0, 168, 136), "fornalhainfernal": (210, 142, 5),
    "void123": (226, 77, 139), "torredasilusoes": (10, 172, 35),
    "terradojulgamento": (152, 135, 239),
}
# semanas que cabem nos graficos com o numero de cada uma legivel (o
# comeco de cada personagem usa o historico inteiro)
SEMANAS_NOS_GRAFICOS = 10

_ARQUIVOS_FONTE = {
    "normal": "segoeui.ttf", "semi": "seguisb.ttf",
    "bold": "segoeuib.ttf", "black": "seguibl.ttf",
}
_cache_fontes = {}


def _fonte(tamanho, peso="normal"):
    chave = (tamanho, peso)
    if chave not in _cache_fontes:
        caminho = os.path.join(os.environ.get("WINDIR", r"C:\Windows"),
                               "Fonts", _ARQUIVOS_FONTE[peso])
        try:
            _cache_fontes[chave] = ImageFont.truetype(caminho, tamanho)
        except OSError:
            _cache_fontes[chave] = ImageFont.load_default(tamanho)
    return _cache_fontes[chave]


# ------------------------------------------------------------ formatacao
def numero(valor):
    """618002 -> '618.002' (milhar com ponto, como o app)."""
    if valor is None:
        return "—"
    return f"{int(round(valor)):,}".replace(",", ".")


def curto(valor):
    """618002 -> '618 mil'; 1250000 -> '1,25 mi'; 1800 -> '1.800'
    (eixos dos graficos)."""
    if valor is None:
        return ""
    valor = float(valor)
    if abs(valor) >= 1_000_000:
        return f"{valor / 1_000_000:.2f}".rstrip("0").rstrip(".").replace(
            ".", ",") + " mi"
    if abs(valor) >= 10_000:
        return f"{valor / 1_000:.0f} mil"
    # abaixo de 10 mil o numero inteiro (a colecao vai ate 2.500: "2 mil"
    # em todas as marcas de 1.700 a 1.900 nao dizia nada)
    return numero(valor)


def diferenca_texto(diferenca, percentual=None):
    """'+30.000 (+7,5%)' / '−12' / 'sem mudança'."""
    if diferenca is None:
        return ""
    if round(diferenca) == 0:
        return "sem mudança"
    sinal = "+" if diferenca > 0 else "\u2212"
    texto = sinal + numero(abs(diferenca))
    if percentual is not None:
        texto += f" ({sinal}{abs(percentual):.1f}%)".replace(".", ",")
    return texto


def _cor_da_diferenca(diferenca):
    if diferenca is None or round(diferenca) == 0:
        return SUAVE
    return VERDE if diferenca > 0 else VERMELHO


def rotulo_semana(semana):
    """O rotulo do eixo: inicio da semana (dd/mm) ou 'atual'."""
    if semana["data"] is None:
        return "atual"
    inicio, _fim = h.intervalo_da_semana(semana["data"])
    return inicio.strftime("%d/%m")


# ---------------------------------------------------------------- desenho
def _texto(d, xy, texto, tamanho, cor=TEXTO, peso="normal", ancora="la"):
    d.text(xy, texto, font=_fonte(tamanho, peso), fill=cor, anchor=ancora)


def _largura(texto, tamanho, peso="normal"):
    return _fonte(tamanho, peso).getlength(texto)


def _painel(img, caixa, raio=16):
    return tv._vidro(img, caixa, raio, alfa=200, borda_alfa=36)


def _titulo_secao(d, x, y, texto):
    _texto(d, (x, y), texto.upper(), 13, ROXO, "bold")


def _escala(valores, minimo_zero=False):
    """(menor, maior) do eixo, com folga, para os valores dados."""
    numeros = [v for v in valores if v is not None]
    if not numeros:
        return 0, 1
    menor, maior = min(numeros), max(numeros)
    if minimo_zero:
        menor = 0
    if maior == menor:
        # ataque, pecas e desafios nunca sao negativos: o eixo nao desce
        # abaixo de zero
        folga = abs(maior) * 0.1 or 1
        return max(0, menor - folga), maior + folga
    folga = (maior - menor) * 0.15
    return (menor if minimo_zero else max(0, menor - folga)), maior + folga


def marcas(menor, maior, quantas=3):
    """Marcas "redondas" do eixo (1, 2, 2,5 ou 5 x 10^n; passo >= 1)."""
    import math
    bruto = max((maior - menor) / quantas, 1e-9)
    potencia = 10 ** math.floor(math.log10(bruto))
    passo = next(m * potencia for m in (1, 2, 2.5, 5, 10)
                 if m * potencia >= bruto)
    passo = max(passo, 1)
    inicio = math.floor(menor / passo) * passo
    fim = math.ceil(maior / passo) * passo
    if fim == inicio:
        fim = inicio + passo
    return [inicio + passo * i
            for i in range(int(round((fim - inicio) / passo)) + 1)]


def _grafico_linha(d, caixa, rotulos, valores, cor, parcial_ultimo):
    """Linha com pontos; o ultimo ponto (semana atual) fica vazado."""
    x1, y1, x2, y2 = caixa
    area_x1 = x1 + 64
    eixo = marcas(*_escala(valores))
    menor, maior = eixo[0], eixo[-1]
    for valor in eixo:
        y = y2 - (y2 - y1) * (valor - menor) / (maior - menor)
        d.line((area_x1, y, x2, y), fill=GRADE, width=1)
        _texto(d, (area_x1 - 10, y), curto(valor), 12, APAGADO, ancora="rm")
    n = len(valores)
    folga = 28                    # o numero do 1o ponto nao encosta no eixo
    passo = (x2 - area_x1 - folga - 15) / max(1, n - 1)
    pontos = []
    for i, valor in enumerate(valores):
        x = (area_x1 + folga + passo * i if n > 1 else (area_x1 + x2) / 2)
        y = None if valor is None else \
            y2 - (y2 - y1) * (valor - menor) / (maior - menor)
        pontos.append((x, y))
        _texto(d, (x, y2 + 12), rotulos[i], 12, SUAVE, ancora="mt")
    validos = [(i, p) for i, p in enumerate(pontos) if p[1] is not None]
    for (i, a), (_j, b) in zip(validos, validos[1:]):
        if parcial_ultimo and _j == n - 1:
            _tracejado(d, a, b, cor)
        else:
            d.line((a, b), fill=cor, width=3)
    for i, (x, y) in validos:
        raio = 6
        if parcial_ultimo and i == n - 1:
            d.ellipse((x - raio, y - raio, x + raio, y + raio),
                      fill=FUNDO, outline=cor, width=3)
        else:
            d.ellipse((x - raio, y - raio, x + raio, y + raio), fill=cor)
    # o numero de cada semana; num "vale" (ou quando a linha desce ate a
    # ultima semana) ele vai embaixo do ponto, para a linha nao cobrir
    for k, (i, (x, y)) in enumerate(validos):
        vizinhos = [validos[j][1][1] for j in (k - 1, k + 1)
                    if 0 <= j < len(validos)]
        embaixo = (bool(vizinhos) and all(v < y - 4 for v in vizinhos)
                   and (len(vizinhos) == 2 or k > 0) and y + 24 < y2 + 10)
        d.text((x, y + 11 if embaixo else y - 11), numero(valores[i]),
               font=_fonte(13, "semi"), fill=TEXTO, stroke_width=3,
               stroke_fill=VIDRO, anchor="mt" if embaixo else "mb")


def _tracejado(d, a, b, cor, traco=8):
    (xa, ya), (xb, yb) = a, b
    comprimento = max(1.0, ((xb - xa) ** 2 + (yb - ya) ** 2) ** 0.5)
    passos = int(comprimento // traco)
    for k in range(0, passos, 2):
        t1, t2 = k / passos, min(1, (k + 1) / passos)
        d.line((xa + (xb - xa) * t1, ya + (yb - ya) * t1,
                xa + (xb - xa) * t2, ya + (yb - ya) * t2), fill=cor, width=3)


ALTURA_BARRAS = 210
ALTURA_LINHA_TABELA = 24
COLUNA_NOMES = 170


def altura_barras(series):
    """Altura do painel de barras com a tabela de `series` linhas (com uma
    serie so nao ha tabela: o numero em cima da barra ja diz tudo)."""
    if series == 1:
        return 78 + ALTURA_BARRAS + 46
    return 78 + ALTURA_BARRAS + 40 + series * ALTURA_LINHA_TABELA + 14


def _barras_com_tabela(d, x, y, largura, rotulos, series, parcial_ultimo,
                       maior=0):
    """Barras empilhadas por semana e, embaixo de cada uma, o numero exato
    de cada parte. series = [(nome, valores, cor), ...], de baixo para cima
    (a tabela segue a ordem da pilha, de cima para baixo). `maior` iguala o
    eixo de graficos vizinhos; uma serie so dispensa a tabela."""
    n = len(rotulos)
    totais = [sum(v[i] or 0 for _n, v, _c in series) for i in range(n)]
    eixo = marcas(0, max(1, maior, *totais), quantas=4)
    maximo = eixo[-1]
    area_x1 = x + (COLUNA_NOMES if len(series) > 1 else 40)
    x2, y2 = x + largura, y + ALTURA_BARRAS
    for valor in eixo:
        gy = y2 - ALTURA_BARRAS * valor / maximo
        d.line((area_x1, gy, x2, gy), fill=GRADE, width=1)
        _texto(d, (area_x1 - 10, gy), numero(valor), 12, APAGADO, ancora="rm")
    faixa = (x2 - area_x1) / max(1, n)
    meia_barra = min(56, faixa * 0.6) / 2
    centros = [area_x1 + faixa * (i + 0.5) for i in range(n)]
    for i, cx in enumerate(centros):
        base = y2
        for _nome, valores, cor in series:
            altura = ALTURA_BARRAS * (valores[i] or 0) / maximo
            if altura <= 0:
                continue
            # 2 px de vao entre as partes
            topo = min(base - altura + 2, base - 1)
            caixa = (cx - meia_barra, topo, cx + meia_barra, base)
            if parcial_ultimo and i == n - 1 and base - topo > 6:
                d.rectangle(caixa, outline=cor, width=2)
            else:
                d.rectangle(caixa, fill=cor)
            base -= altura
        _texto(d, (cx, base - 5), numero(totais[i]), 14, TEXTO, "bold",
               ancora="mb")
        _texto(d, (cx, y2 + 10), rotulos[i], 12, SUAVE, ancora="mt")
    if len(series) == 1:
        return
    for k, (nome, valores, cor) in enumerate(reversed(series)):
        ly = y2 + 40 + (k + 0.5) * ALTURA_LINHA_TABELA
        d.line((x, ly - ALTURA_LINHA_TABELA / 2, x2,
                ly - ALTURA_LINHA_TABELA / 2), fill=GRADE, width=1)
        d.rounded_rectangle((x, ly - 6, x + 12, ly + 6), radius=3, fill=cor)
        _texto(d, (x + 20, ly), nome, 13, SUAVE, ancora="lm")
        for cx, valor in zip(centros, valores):
            _texto(d, (cx, ly), numero(valor or 0), 13,
                   TEXTO if valor else APAGADO, "semi", ancora="mm")


ALTURA_LINHA_PECAS = 27


def _marca(d, cx, cy, tem):
    """O check verde (tem) ou o X vermelho (falta)."""
    if tem:
        d.line((cx - 6, cy, cx - 2, cy + 5, cx + 7, cy - 5), fill=VERDE,
               width=3, joint="curve")
    else:
        d.line((cx - 4, cy - 4, cx + 4, cy + 4), fill=VERMELHO, width=2)
        d.line((cx - 4, cy + 4, cx + 4, cy - 4), fill=VERMELHO, width=2)


def _quem_tem_as_pecas(img, y, semana):
    """Painel: cada personagem numa linha e cada peca numa coluna."""
    linhas = h.pecas_por_personagem(semana)
    pecas = h.EQUIPAMENTOS + h.ACESSORIOS
    altura = 104 + (len(linhas) + 1) * ALTURA_LINHA_PECAS + 14
    img = _painel(img, (MARGEM, y, LARGURA - MARGEM, y + altura))
    d = ImageDraw.Draw(img)
    x1, x2 = MARGEM + 24, LARGURA - MARGEM - 24
    _titulo_secao(d, x1, y + 22, "Peças do Void: quem tem e quem falta")
    lx = x2 - 122
    for tem, nome in ((True, "tem"), (False, "falta")):
        _marca(d, lx, y + 31, tem)
        _texto(d, (lx + 14, y + 31), nome, 13, SUAVE, ancora="lm")
        lx += 68
    col1, largura_col = x1 + 130, (x2 - x1 - 130 - 62) / len(pecas)
    centros = [col1 + largura_col * (i + 0.5) for i in range(len(pecas))]
    # os acessorios um pouco separados dos equipamentos
    centros = [cx + (10 if i >= len(h.EQUIPAMENTOS) else 0)
               for i, cx in enumerate(centros)]
    _texto(d, (centros[0] - 24, y + 54), "EQUIPAMENTOS", 11, ROXO, "bold")
    _texto(d, (centros[len(h.EQUIPAMENTOS)] - 24, y + 54), "ACESSÓRIOS", 11,
           LILAS, "bold")
    for cx, (_chave, rotulo) in zip(centros, pecas):
        _texto(d, (cx, y + 84), rotulo, 12, SUAVE, ancora="mm")
    ly = y + 98
    for nome, tem in linhas:
        d.line((x1, ly, x2, ly), fill=GRADE, width=1)
        cy = ly + ALTURA_LINHA_PECAS / 2
        _texto(d, (x1, cy), nome, 14, TEXTO, "semi", ancora="lm")
        for cx, (chave, _rotulo) in zip(centros, pecas):
            _marca(d, cx, cy, chave in tem)
        completo = len(tem) == len(pecas)
        _texto(d, (x2, cy), f"{len(tem)}/{len(pecas)}", 13,
               VERDE if completo else TEXTO, "semi", ancora="rm")
        ly += ALTURA_LINHA_PECAS
    d.line((x1, ly, x2, ly), fill=SUAVE, width=1)
    cy = ly + ALTURA_LINHA_PECAS / 2 + 2
    _texto(d, (x1, cy), "Quantos faltam", 13, SUAVE, "semi", ancora="lm")
    for cx, (chave, _rotulo) in zip(centros, pecas):
        faltam = sum(chave not in tem for _nome, tem in linhas)
        _texto(d, (cx, cy), str(faltam), 13, TEXTO if faltam else VERDE,
               "bold", ancora="mm")
    return img, altura


def _barra_horizontal(d, x, y, largura, rotulo, valor, maximo, cor,
                      largura_rotulo=96):
    """Rotulo a esquerda, barra no meio e 'valor/maximo' a direita."""
    _texto(d, (x, y + 9), rotulo, 14, SUAVE, ancora="lm")
    bx1, bx2 = x + largura_rotulo, x + largura - 56
    d.rounded_rectangle((bx1, y + 3, bx2, y + 15), radius=6, fill=GRADE)
    if maximo and valor:
        fim = bx1 + (bx2 - bx1) * min(1, valor / maximo)
        d.rounded_rectangle((bx1, y + 3, max(bx1 + 12, fim), y + 15),
                            radius=6, fill=cor)
    _texto(d, (x + largura, y + 9), f"{valor}/{maximo}", 13, TEXTO, "semi",
           ancora="rm")


def _sparkline(d, caixa, valores, cor):
    x1, y1, x2, y2 = caixa
    numeros = [v for v in valores if v is not None]
    if len(numeros) < 2:
        d.line((x1, (y1 + y2) / 2, x2, (y1 + y2) / 2), fill=GRADE, width=2)
        return
    menor, maior = min(numeros), max(numeros)
    faixa = (maior - menor) or 1
    passo = (x2 - x1) / (len(valores) - 1)
    pontos = [(x1 + passo * i, y2 - (y2 - y1) * (v - menor) / faixa)
              for i, v in enumerate(valores) if v is not None]
    d.line(pontos, fill=cor, width=2)
    fx, fy = pontos[-1]
    d.ellipse((fx - 3, fy - 3, fx + 3, fy + 3), fill=cor)


# ------------------------------------------------------------ a pagina
def _cabecalho(img, titulo_semana, nick):
    altura = 210
    try:
        arte = tv.render_arte(caminhos.fundo_principal(), LARGURA, altura)
        img.paste(arte, (0, 0))
    except Exception:
        falha("desenhar a arte da pagina de evolucao")
    # escurece a base para o texto e o resto da pagina se encontrarem
    sombra = Image.new("RGBA", (LARGURA, altura), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sombra)
    for y in range(altura):
        alfa = int(255 * max(0, (y - altura * 0.35) / (altura * 0.65)) ** 1.4)
        ds.line((0, y, LARGURA, y), fill=FUNDO + (alfa,))
    img.paste(Image.alpha_composite(img.crop((0, 0, LARGURA, altura))
                                    .convert("RGBA"), sombra).convert("RGB"),
              (0, 0))
    d = ImageDraw.Draw(img)
    _texto(d, (MARGEM, 50), "EVOLUÇÃO SEMANAL", 14, LILAS, "bold")
    _texto(d, (MARGEM, 70), "Caminho da Maestria", 44, TEXTO, "black")
    linha = titulo_semana + (f"  ·  {nick}" if nick else "")
    _texto(d, (MARGEM, 134), linha, 17, SUAVE, "semi")
    return altura


ALTURA_DESTAQUE = 150
LADO_RETRATO = 104


def _retrato(nome):
    """O retrato do personagem (RGBA) ou None se nao houver."""
    try:
        from card_personagem import caminho_retrato, retrato_pronto
        pasta = os.path.join(caminhos.assets_dir(), "assets", "personagens")
        caminho = caminho_retrato(nome, pasta)
        if caminho:
            return retrato_pronto(caminho, LADO_RETRATO, LADO_RETRATO)
    except Exception:
        falha("[Evolucao] retrato do destaque")
    return None


def _destaques(img, y, destaques):
    """Dois paineis: quem mais evoluiu (verde) e quem menos (vermelho)."""
    meia = (LARGURA - 2 * MARGEM - VAO) / 2
    for lado, (rotulo, cor, item) in enumerate([
            ("MAIS EVOLUIU NA SEMANA", VERDE, destaques[0]),
            ("MENOS EVOLUIU NA SEMANA", VERMELHO, destaques[1])]):
        x = MARGEM + lado * (meia + VAO)
        caixa = (x, y, x + meia, y + ALTURA_DESTAQUE)
        img = _painel(img, caixa)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle(caixa, radius=16, outline=cor, width=2)
        # o retrato a esquerda (ou as iniciais num circulo)
        rx, ry = x + 22, y + (ALTURA_DESTAQUE - LADO_RETRATO) / 2
        retrato = _retrato(item["nome"])
        if retrato is not None:
            img.paste(retrato, (int(rx + (LADO_RETRATO - retrato.width) / 2),
                                int(ry + (LADO_RETRATO - retrato.height) / 2)),
                      retrato)
            d = ImageDraw.Draw(img)
        else:
            d.ellipse((rx, ry, rx + LADO_RETRATO, ry + LADO_RETRATO),
                      fill=GRADE)
            _texto(d, (rx + LADO_RETRATO / 2, ry + LADO_RETRATO / 2),
                   str(item["nome"])[:2], 30, TEXTO, "bold", ancora="mm")
        tx = rx + LADO_RETRATO + 20
        _texto(d, (tx, y + 22), rotulo, 12, cor, "bold")
        _texto(d, (tx, y + 40), str(item["nome"]), 26, TEXTO, "bold")
        _texto(d, (tx, y + 78), f"Ataque Total {numero(item['poder'])}", 13,
               APAGADO)
        texto = diferenca_texto(item["diferenca"], item["percentual"])
        _texto(d, (tx, y + 100), texto, 22,
               _cor_da_diferenca(item["diferenca"]), "bold")
    return img


def _indice_destaque(todas, destaque):
    if destaque is not None:
        for i, semana in enumerate(todas):
            if semana["data"] == destaque:
                return i
    return len(todas) - 1


def montar(semanas, atual, destaque=None, nick="", versao=""):
    """A pagina inteira (PIL.Image RGB)."""
    todas = list(semanas) + ([atual] if atual else [])
    if not todas:
        todas = [{"data": None, "personagens": {}}]
    indice = _indice_destaque(todas, destaque)
    semana = todas[indice]
    anterior = todas[indice - 1] if indice > 0 else None
    parcial = todas[-1]["data"] is None

    if semana["data"] is None:
        titulo = ("Semana atual (parcial), desde "
                  f"{h.ultimo_reset().strftime('%d/%m/%Y')}")
    else:
        inicio, fim = h.intervalo_da_semana(semana["data"])
        titulo = (f"Semana de {inicio.strftime('%d/%m')} a "
                  f"{fim.strftime('%d/%m/%Y')}")

    img = Image.new("RGB", (LARGURA, 6000), FUNDO)
    y = _cabecalho(img, titulo, nick) + 6
    largura_util = LARGURA - 2 * MARGEM

    # --- 5 numeros de destaque -----------------------------------------
    nivel = semana.get("nivel_chaser")
    nivel_ant = anterior.get("nivel_chaser") if anterior else None
    colecao = semana.get("colecao_cartas")
    colecao_ant = anterior.get("colecao_cartas") if anterior else None
    medio = h.ataque_medio(semana)
    medio_ant = h.ataque_medio(anterior) if anterior else None
    pecas = h.contagem_pecas(semana)
    pecas_ant = h.contagem_pecas(anterior) if anterior else None
    desafios = h.contagem_desafios(semana)
    desafios_ant = h.contagem_desafios(anterior) if anterior else None

    total_pecas = pecas["equipamentos"] + pecas["acessorios"]
    max_pecas = pecas["max_equipamentos"] + pecas["max_acessorios"]
    tiles = [
        ("Ataque Total médio", numero(medio), "",
         h.variacao(medio, medio_ant)),
        ("Level Chaser", numero(nivel), "nível da conta",
         h.variacao(nivel, nivel_ant)),
        ("Coleção de cartas", numero(colecao), "nível da coleção",
         h.variacao(colecao, colecao_ant)),
        ("Peças do Void", f"{total_pecas}/{max_pecas}",
         f"Equip. {pecas['equipamentos']}/{pecas['max_equipamentos']}"
         f" · Acess. {pecas['acessorios']}/{pecas['max_acessorios']}",
         h.variacao(total_pecas, (pecas_ant["equipamentos"]
                                  + pecas_ant["acessorios"])
                    if pecas_ant else None)),
        ("Desafios semanais", f"{desafios['total']}/{desafios['maximo']}",
         "feitos na semana",
         h.variacao(desafios["total"],
                    desafios_ant["total"] if desafios_ant else None)),
    ]
    largura_tile = (largura_util - (len(tiles) - 1) * VAO) / len(tiles)
    altura_tile = 132
    for i, (rotulo, valor, sub, (dif, pct)) in enumerate(tiles):
        x = MARGEM + i * (largura_tile + VAO)
        img = _painel(img, (x, y, x + largura_tile, y + altura_tile))
        d = ImageDraw.Draw(img)
        _texto(d, (x + 22, y + 20), rotulo.upper(), 12, SUAVE, "bold")
        _texto(d, (x + 22, y + 40), valor, 34, TEXTO, "bold")
        if sub:
            _texto(d, (x + 22, y + 88), sub, 12, APAGADO)
        texto_dif = diferenca_texto(dif, pct if i == 0 else None)
        if texto_dif:
            texto_dif += " vs anterior"
        elif anterior is None and semana["data"] is None:
            texto_dif = "começa no próximo reset"
        elif anterior is None:
            texto_dif = "primeira semana registrada"
        _texto(d, (x + 22, y + 106), texto_dif, 12, _cor_da_diferenca(dif),
               "semi")
    y += altura_tile + VAO

    # --- quem mais e quem menos evoluiu na semana em destaque -----------
    destaques = h.destaques_da_semana(todas[:indice + 1])
    if destaques:
        img = _destaques(img, y, destaques)
        y += ALTURA_DESTAQUE + VAO

    visiveis = todas[-SEMANAS_NOS_GRAFICOS:]
    rotulos = [rotulo_semana(s) for s in visiveis]
    sufixo = (f" (últimas {len(visiveis)} semanas)"
              if len(visiveis) < len(todas) else "")

    # --- ataque total medio por semana -----------------------------------
    altura_painel = 300
    img = _painel(img, (MARGEM, y, LARGURA - MARGEM, y + altura_painel))
    d = ImageDraw.Draw(img)
    _titulo_secao(d, MARGEM + 24, y + 22, "Ataque Total médio da conta" + sufixo)
    _grafico_linha(d, (MARGEM + 24, y + 70, LARGURA - MARGEM - 30,
                       y + altura_painel - 50),
                   rotulos, [h.ataque_medio(s) for s in visiveis], ROXO, parcial)
    y += altura_painel + VAO

    # --- level chaser e colecao de cartas por semana (lado a lado) -------
    meia = (largura_util - VAO) / 2
    altura_painel = 250
    for lado, (titulo_painel, chave, cor) in enumerate([
            ("Level Chaser da conta", "nivel_chaser", LARANJA),
            ("Coleção de cartas da conta", "colecao_cartas", CIANO)]):
        x = MARGEM + lado * (meia + VAO)
        img = _painel(img, (x, y, x + meia, y + altura_painel))
        d = ImageDraw.Draw(img)
        _titulo_secao(d, x + 24, y + 22, titulo_painel)
        _grafico_linha(d, (x + 24, y + 70, x + meia - 30,
                           y + altura_painel - 50),
                       rotulos, [s.get(chave) for s in visiveis], cor, parcial)
    y += altura_painel + VAO

    # --- pecas por semana: equipamentos e acessorios (lado a lado, no
    # mesmo eixo, para as barras dos dois se compararem) -----------------
    contagens = [h.contagem_pecas(s) for s in visiveis]
    maior = max(max(c["equipamentos"], c["acessorios"]) for c in contagens)
    altura_painel = altura_barras(1)
    for lado, (nome, chave, cor) in enumerate([
            ("Equipamentos", "equipamentos", ROXO),
            ("Acessórios", "acessorios", LILAS)]):
        x = MARGEM + lado * (meia + VAO)
        img = _painel(img, (x, y, x + meia, y + altura_painel))
        d = ImageDraw.Draw(img)
        _titulo_secao(d, x + 24, y + 22,
                      f"{nome} do Void por semana" + sufixo)
        _barras_com_tabela(d, x + 24, y + 78, meia - 48, rotulos,
                           [(nome, [c[chave] for c in contagens], cor)],
                           parcial, maior)
    y += altura_painel + VAO

    # --- desafios por semana (com o numero de cada um) -------------------
    feitos = [h.contagem_desafios(s)["por_desafio"] for s in visiveis]
    series = [(rotulo, [f[chave] for f in feitos], CORES_DESAFIOS[chave])
              for chave, rotulo in h.DESAFIOS]
    altura_painel = altura_barras(len(series))
    img = _painel(img, (MARGEM, y, LARGURA - MARGEM, y + altura_painel))
    d = ImageDraw.Draw(img)
    _titulo_secao(d, MARGEM + 24, y + 22, "Desafios semanais feitos" + sufixo)
    _barras_com_tabela(d, MARGEM + 24, y + 78, largura_util - 48, rotulos,
                       series, parcial)
    y += altura_painel + VAO

    # --- pecas por tipo (semana em destaque) ------------------------------
    linhas = max(len(h.EQUIPAMENTOS), len(h.ACESSORIOS))
    altura_painel = 70 + linhas * 30 + 12
    img = _painel(img, (MARGEM, y, LARGURA - MARGEM, y + altura_painel))
    d = ImageDraw.Draw(img)
    _titulo_secao(d, MARGEM + 24, y + 22,
                  "Peças do Void: quantos personagens têm cada uma")
    n = len(semana["personagens"])
    for coluna, (nome_grupo, grupo, cor) in enumerate([
            ("EQUIPAMENTOS", h.EQUIPAMENTOS, ROXO),
            ("ACESSÓRIOS", h.ACESSORIOS, LILAS)]):
        x = MARGEM + 24 + coluna * (meia + VAO)
        _texto(d, (x, y + 52), nome_grupo, 11, APAGADO, "bold")
        for linha, (chave, rotulo) in enumerate(grupo):
            _barra_horizontal(d, x, y + 74 + linha * 30, meia - 48, rotulo,
                              pecas["por_peca"][chave], n, cor)
    y += altura_painel + VAO

    # --- quem tem e quem falta (semana em destaque) ----------------------
    img, altura_painel = _quem_tem_as_pecas(img, y, semana)
    y += altura_painel + VAO

    # --- desafios por tipo (semana em destaque) -----------------------
    altura_painel = 70 + 4 * 30 + 12
    img = _painel(img, (MARGEM, y, LARGURA - MARGEM, y + altura_painel))
    d = ImageDraw.Draw(img)
    _titulo_secao(d, MARGEM + 24, y + 22, "Desafios semanais: quantos "
                                          "personagens fizeram cada um")
    for i, (chave, rotulo) in enumerate(h.DESAFIOS):
        coluna, linha = i // 4, i % 4
        x = MARGEM + 24 + coluna * (meia + VAO)
        _barra_horizontal(d, x, y + 56 + linha * 30, meia - 48,
                          rotulo, desafios["por_desafio"][chave],
                          desafios["maximo_por_desafio"][chave], AMARELO,
                          largura_rotulo=150)
    y += altura_painel + VAO

    # --- ataque total por personagem ------------------------------------
    # ate a semana em destaque (a mesma dos numeros do topo)
    evolucao = h.evolucao_personagens(todas[:indice + 1])
    por_coluna = (len(evolucao) + 1) // 2
    altura_linha = 50
    altura_painel = 66 + max(1, por_coluna) * altura_linha + 14
    img = _painel(img, (MARGEM, y, LARGURA - MARGEM, y + altura_painel))
    d = ImageDraw.Draw(img)
    _titulo_secao(d, MARGEM + 24, y + 22, "Ataque Total por personagem: "
                                          "do começo até agora")
    for i, (nome, serie, atual_poder, dif) in enumerate(evolucao):
        coluna, linha = i // max(1, por_coluna), i % max(1, por_coluna)
        x = MARGEM + 24 + coluna * (meia + VAO)
        ly = y + 58 + linha * altura_linha
        meio = ly + 21
        _texto(d, (x, meio), f"{i + 1}.", 13, APAGADO, ancora="lm")
        _texto(d, (x + 30, meio), nome, 15, TEXTO, "semi", ancora="lm")
        # valor inicial (1a semana registrada) -> grafico -> valor atual
        comeco, total = h.desde_o_comeco(serie)
        if comeco is not None:
            _texto(d, (x + 156, meio), numero(comeco), 13, SUAVE, "semi",
                   ancora="rm")
        _sparkline(d, (x + 166, meio - 9, x + 222, meio + 9), serie, LILAS)
        _texto(d, (x + 308, meio), numero(atual_poder), 15, TEXTO, "bold",
               ancora="rm")
        direita = x + meia - 48
        _texto(d, (direita, meio - 9 if comeco is not None else meio),
               f"{diferenca_texto(dif)} na semana" if dif else
               ("0 na semana" if dif == 0 else "—"), 12,
               _cor_da_diferenca(dif), "semi", ancora="rm")
        if comeco is not None:
            _texto(d, (direita, meio + 10), f"{diferenca_texto(total)} no total"
                   if total else "0 no total", 12,
                   _cor_da_diferenca(total), "semi", ancora="rm")
    y += altura_painel + 16

    # --- rodape -----------------------------------------------------------
    d = ImageDraw.Draw(img)
    rodape = (f"Caminho da Maestria {versao}  ·  gerado em "
              f"{datetime.now():%d/%m/%Y %H:%M}")
    if parcial:
        rodape += "  ·  'atual' = semana em andamento (parcial)"
    _texto(d, (LARGURA / 2, y + 8), rodape, 12, APAGADO, ancora="mt")
    return img.crop((0, 0, LARGURA, y + 40))
