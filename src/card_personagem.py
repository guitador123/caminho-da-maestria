# -*- coding: utf-8 -*-
"""
Card de personagem da tela "Caminho da Maestria".

Desenhado direto no canvas principal (NÃO é um widget): a classe delega
create_text/create_image/... ao canvas pai aplicando a origem (x0, y0) e a
escala. Assim os 25 cards ficam no mesmo canvas e rolam junto com a tela.

Escala: 1.0 no tamanho de design (1152px) e até 1.6 no QHD (2560px).
"""

import os

import tkinter as tk
from PIL import Image, ImageDraw, ImageFilter, ImageTk

from opcoes import normalizar
import arvore_despertar as arvore
from registro import falha
from dados_app import (pode_usar_void, CONTADORES_VOID,
                       abreviar_ataque, formatar_percentual, soma_no_milhar,
                       ler_titulos, ler_cartas, estado_da_carta,
                       coluna_cartas, PECAS_COM_CARTAS, SLOTS_CARTAS,
                       coluna_pedra, ler_pedra, cor_da_pedra, status_forte,
                       ler_pet, coluna_propriedades, ler_propriedades,
                       raridade_da_propriedade, recomendada,
                       recomendadas_na_peca, formatar_propriedade,
                       NOMES_PROPRIEDADES, NOMES_RARIDADES,
                       PECAS_COM_PROPRIEDADES, SLOTS_PROPRIEDADES)

# --------------------------------------------------------------------- cores
CORES = {
    "fundo": "#141221",
    "cartao": "#1b1930",
    "cartao_borda": "#2f2a48",
    "cabecalho": "#241f3d",
    "painel": "#232034",
    "painel_borda": "#2f2b47",
    "texto": "#f2f0fa",
    "suave": "#a49dc4",
    "fraco": "#6f688f",
    "roxo": "#a78bfa",
    "roxo_forte": "#8b5cf6",
    "verde": "#22c55e",
    "vermelho": "#f43f5e",
    "dourado": "#f5c451",
    "chip_verde": "#15803d",
    "chip_vermelho": "#b91c1c",
    "chip_violeta": "#6d28d9",
}

LARGURA = 360            # largura base (design 1152); +20 no painel Void
MARGEM = 16
ALTURA_CABECALHO = 150
# Area FIXA do retrato no cabecalho: assim o texto (eyebrow, titulo,
# credito) fica igual em TODOS os cards e o retrato nunca invade o badge
# do nome.
RETRATO_LARGURA = 112
RETRATO_TOPO = 46
ESCALA_MAX = 1.6         # no QHD (2560)
# onde comeca o nome das pecas do Void (antes dele: check + chip da pedra)
X_NOME_PECA = 66
# Altura do card no design (escala 1.0). O app usa isso para escolher a
# escala do card conforme a resolucao (para o card caber inteiro na tela).
ALTURA_CARD_BASE = 1208       # +64 da faixa de status (15.1), +56 do pet (20),
                              # +48 do respiro, +18 da etiqueta e +32 da
                              # barra de vista do Void, +40 da frase
                              # inteira do Despertar
# linhas reservadas para o proximo passo do Despertar/Libertacao
LINHAS_PASSO = 3
# respiro entre as linhas do painel Void (o chip da pedra nao encosta)
RESPIRO_PECA = 4
# a faixa do pet (20), entre os status e o progresso
COR_PET = "#5eead4"             # a patinha (verde-agua)
COR_PET_CHIP = ("#0f766e", "#ecfeff")
# o botao "Usar 40" do Void (12/12)
COR_VOID40 = "#f5c451"
COR_SEM_PET = "#4b4570"

PECAS_VOID = [
    ("arma", "Arma"), ("luvas", "Luvas"), ("cota", "Cota"), ("botas", "Botas"),
    ("capa", "Capa"), ("calca", "Cal\u00e7a"), ("elmo", "Elmo"),
    ("escudos", "Escudo"), ("asas", "Asas"), ("facas", "Facas"),
    ("mascara", "M\u00e1scara"), ("diadema", "Diadema"),
]

ACESSORIOS_CARD = [
    ("anel", "Anel"), ("tornozeleira", "Tornozeleira"),
    ("brinco", "Brinco"), ("piercing", "Piercing"),
    ("colar", "Colar"),                  # 15.5
]

# as 7 dungeons semanais (chaves NORMALIZADAS: "Void 4" -> "void4")
DUNGEONS = [
    ("void4", "Void 4"),
    ("altardarunha", "Altar da Ru\u00edna"),
    ("caminhoabissal", "Caminho Abissal"),
    ("fornalhainfernal", "Fornalha Infernal"),
    ("void123", "Void (1, 2 e 3)"),
    ("torredasilusoes", "Torre das Ilus\u00f5es"),
    ("terradojulgamento", "Terra do Julgamento"),
]

# metas da Torre das Ilusoes
TORRE_MAX = 30
LIBERTA_NUCLEOS_MAX = 9
LIBERTA_EPICOS_MAX = 4

# ------------------------------------------------------------------ cores ---
CORES_NOME = {
    "azul": "#60a5fa",
    "amarelo": "#fbbf24",
    "verde": "#4ade80",
    "roxo": "#c084fc",
    "vermelho": "#fb7185",
    "cinza": "#9ca3af",
}

# Cor do chip da pedra do Void pelo nivel (dados_app.cor_da_pedra):
# (fundo, texto)
CORES_PEDRA = {
    "vermelho": ("#e11d48", "#ffffff"),     # +18
    "dourado": ("#f5c451", "#241a05"),      # +17
    "verde": ("#16a34a", "#ffffff"),        # +11 a +16
    "cinza": ("#4b5563", "#e5e7eb"),        # +0 a +10
}

# Cor da raridade das propriedades do Void (23, regra do usuario de 05/12)
CORES_RARIDADE = {
    "comum": "#e5e7eb",         # branco/cinza
    "raro": "#3b82f6",          # azul
    "epico": "#f5c451",         # amarelo/dourado
    "lendario": "#a855f7",      # roxo
    "ancestral": "#ef4444",     # vermelho
}
# a Libertacao sai do LV1 (indice 4) na arvore do Despertar
SAIDA_LIBERTACAO = 4
# as 2 vistas do painel "Equipamentos Void" (as setas trocam)
VISTAS_VOID = ["cartas", "propriedades"]
TITULOS_VISTA = {"cartas": "CARTAS · PEDRAS",
                 "propriedades": "PROPRIEDADES"}

# Regras de cor dos acessórios (definidas pelo usuario em 14/11).
# A busca e por trecho do TEXTO (sem acento e minusculo) e a PRIMEIRA regra que
# casar vence -> as regras especificas vem antes das genericas.
REGRAS_ACESSORIOS = {
    "anel": [
        ("ciclo infinito", "vermelho"),
        ("promessa", "verde"),
        ("infinito iii", "verde"),
        ("infinito ii", "amarelo"),
        ("harkyon", "amarelo"),
        ("piu piu", "azul"),
    ],
    "brinco": [
        ("outro mundo do caos", "vermelho"),
        ("lendario", "roxo"),
        ("perfeita", "roxo"),
        ("epico", "amarelo"),
        ("completa", "amarelo"),
        ("raro", "azul"),
        ("enfraquecida", "azul"),
        ("harkyon", "azul"),
        ("piu piu", "azul"),
    ],
    "tornozeleira": [
        ("apocalipse", "vermelho"),
        ("escuridao", "roxo"),
        ("harmonia", "amarelo"),
        ("consolacao", "amarelo"),
        ("eternidade", "azul"),
    ],
}
# Colar (definido pelo usuario em 24/11)
REGRAS_ACESSORIOS["colar"] = [
    ("julgamento radiante", "azul"),
    ("outro", "cinza"),
]
# brinco e piercing seguem as mesmas regras
REGRAS_ACESSORIOS["piercing"] = REGRAS_ACESSORIOS["brinco"]


def coluna_banco_cartas(peca):
    """A chave das cartas da peca no dict "pecas" do card ("cartascota")."""
    return normalizar(coluna_cartas(peca))


def cor_do_acessorio(chave, valor):
    """Cor de destaque de um acessorio (pelas regras do usuario)."""
    if not valor:
        return None
    alvo = normalizar(valor)
    for trecho, cor in REGRAS_ACESSORIOS.get(chave, ()):
        if normalizar(trecho) in alvo:
            return CORES_NOME[cor]
    return None


# Retratos ATIVOS.
#   USAR_TODOS_OS_RETRATOS = True  -> usa todos os PNG da pasta
#   False -> libera um a um (durante a revisao visual), via RETRATOS_ATIVOS
USAR_TODOS_OS_RETRATOS = True
RETRATOS_ATIVOS = {
    "ai",
}


# Imagens do Tk COMPARTILHADAS entre os cards. Cada PhotoImage ocupa um
# bitmap do Windows (o limite e ~10.000 por programa): com 25 cards de
# dezenas de imagens cada, abrir a conta de outra pessoa na Guilda passava
# do limite e o Tk fechava o app ("Fail to allocate bitmap"). Quase tudo
# no card se repete (quadradinhos, chips, paineis, o fundo): a mesma
# imagem vira UM bitmap, reaproveitado por todos.
LIMITE_FOTOS_COMPARTILHADAS = 1500


def foto_compartilhada(widget, imagem):
    """A PhotoImage de `imagem` (PIL), a mesma para imagens iguais."""
    raiz = widget._root()
    cache = getattr(raiz, "_cache_fotos_card", None)
    if cache is None:
        cache = {}
        raiz._cache_fotos_card = cache
    chave = (imagem.mode, imagem.size, hash(imagem.tobytes()))
    foto = cache.get(chave)
    if foto is None:
        if len(cache) >= LIMITE_FOTOS_COMPARTILHADAS:
            # quem ainda usa uma imagem guarda a propria referencia
            cache.clear()
        foto = ImageTk.PhotoImage(imagem, master=widget)
        cache[chave] = foto
    return foto


# Cache dos retratos ja redimensionados (o resize com LANCZOS de 25 PNGs a
# cada redesenho era o que travava a tela quando o filtro mudava).
_CACHE_RETRATOS = {}


# ...e em disco: os retratos sao WebP grandes (ate 1200 px) e abrir e
# reduzir os 25 levava ~3,5 s toda vez que o app abria. A copia reduzida
# fica em %LOCALAPPDATA%\Caminho da Maestria\cache_retratos (o nome leva a
# data e o tamanho do original: retrato trocado gera outra copia).
LIMITE_CACHE_RETRATOS = 400


def _pasta_cache_retratos():
    import registro
    return os.path.join(registro.PASTA, "cache_retratos")


def _arquivo_cache_retrato(caminho, largura, altura):
    try:
        info = os.stat(caminho)
    except OSError:
        return None
    base = normalizar(os.path.splitext(os.path.basename(caminho))[0]) or "x"
    return os.path.join(
        _pasta_cache_retratos(),
        f"{base}_{int(info.st_mtime)}_{info.st_size}_{int(largura)}x{int(altura)}.png")


def _ler_cache_retrato(arquivo):
    if not arquivo or not os.path.exists(arquivo):
        return None
    try:
        with Image.open(arquivo) as img:
            return img.convert("RGBA")
    except Exception:
        falha("ler o retrato do cache")
        return None


def _gravar_cache_retrato(arquivo, img):
    if not arquivo:
        return
    try:
        pasta = os.path.dirname(arquivo)
        os.makedirs(pasta, exist_ok=True)
        nomes = os.listdir(pasta)
        if len(nomes) >= LIMITE_CACHE_RETRATOS:
            # muitos tamanhos de janela: recomeca (o cache se refaz sozinho)
            for nome in nomes:
                try:
                    os.remove(os.path.join(pasta, nome))
                except OSError:
                    pass
        temporario = arquivo + ".tmp"
        img.save(temporario, "PNG")
        os.replace(temporario, arquivo)
    except Exception:
        falha("gravar o retrato no cache")


def retrato_pronto(caminho, largura, altura):
    """Retrato recortado e redimensionado (com cache na memoria e em disco)."""
    chave = (caminho, int(largura), int(altura))
    if chave in _CACHE_RETRATOS:
        return _CACHE_RETRATOS[chave]
    arquivo = _arquivo_cache_retrato(caminho, largura, altura)
    pronto = _ler_cache_retrato(arquivo)
    if pronto is not None:
        _CACHE_RETRATOS[chave] = pronto
        return pronto
    img = Image.open(caminho).convert("RGBA")
    # corta a borda transparente (a arte vem com muito vazio)
    try:
        caixa = img.getchannel("A").getbbox()
        if caixa:
            img = img.crop(caixa)
    except Exception:
        falha("recortar o retrato")
    escala = min(largura / img.width, altura / img.height)
    img = img.resize((max(1, int(img.width * escala)),
                      max(1, int(img.height * escala))), Image.LANCZOS)
    _CACHE_RETRATOS[chave] = img
    _gravar_cache_retrato(arquivo, img)
    return img


def caminho_retrato(nome, pasta):
    """Arquivo do retrato do personagem (assets/personagens/<nome>.png).

    Se USAR_TODOS_OS_RETRATOS estiver ligado, devolve o arquivo de qualquer
    personagem que tenha PNG na pasta; senao, so os que estiverem em
    RETRATOS_ATIVOS.
    """
    if not nome or not pasta or not os.path.isdir(pasta):
        return None
    base = normalizar(nome)
    if not USAR_TODOS_OS_RETRATOS and base not in RETRATOS_ATIVOS:
        return None
    for arquivo in os.listdir(pasta):
        nome_arquivo, _ = os.path.splitext(arquivo)
        if normalizar(nome_arquivo) == base:
            return os.path.join(pasta, arquivo)
    return None


def _verdadeiro(valor) -> bool:
    if isinstance(valor, bool):
        return valor
    if valor is None:
        return False
    return str(valor).strip().lower() in ("verdadeiro", "true", "1", "t", "sim")


def _fracao(valor):
    """'13 / 13' -> (13, 13)."""
    if valor is None:
        return (0, 0)
    texto = str(valor).replace("/", " ").split()
    try:
        atual = int(texto[0])
        total = int(texto[1]) if len(texto) > 1 else 0
        return (atual, total)
    except (ValueError, IndexError):
        return (0, 0)


def _pilula_brilho(largura, altura, cor, borda, brilho=True, escala=1.0):
    """Moldura arredondada (o numero do Void com 40+) com um brilho em volta.
    A imagem tem uma folga para o brilho: e desenhada centralizada."""
    folga = int(round(8 * escala))
    w, h = int(round(largura)), int(round(altura))
    img = Image.new("RGBA", (w + 2 * folga, h + 2 * folga), (0, 0, 0, 0))
    raio = h / 2.6
    if brilho:
        halo = Image.new("RGBA", img.size, (0, 0, 0, 0))
        r, g, b = (int(borda[i:i + 2], 16) for i in (1, 3, 5))
        ImageDraw.Draw(halo).rounded_rectangle(
            (folga - 2, folga - 2, folga + w + 1, folga + h + 1), radius=raio,
            fill=(r, g, b, 120))
        img = Image.alpha_composite(img, halo.filter(
            ImageFilter.GaussianBlur(max(2, 5 * escala))))
    ImageDraw.Draw(img).rounded_rectangle(
        (folga, folga, folga + w - 1, folga + h - 1), radius=raio, fill=cor,
        outline=borda, width=max(1, int(round(1.6 * escala))))
    return img


def _inteiro(valor, padrao=0):
    """'16 / 30' ou 16 -> 16."""
    if valor is None or valor == "":
        return padrao
    try:
        return int(float(str(valor).replace("/", " ").split()[0]))
    except (ValueError, IndexError):
        return padrao


class CardPersonagem:
    """Card de um personagem (como no mockup, no tema escuro do app)."""

    _contador = 0
    # a vista do painel "Equipamentos Void" de cada personagem (23): fica
    # guardada aqui para o card redesenhado (e o refeito) nao voltar
    _vistas = {}

    def __init__(self, canvas, x, y, dados, ao_abrir=None, pasta_retratos=None,
                 escala=1.0, ao_missao=None, ao_cartas=None, ao_pet=None,
                 ao_propriedades=None, ao_vista=None, ao_despertar=None,
                 ao_void40=None):
        self.canvas = canvas
        self.x0 = x
        self.y0 = y
        self.s = escala
        self.dados = dados
        self.ao_abrir = ao_abrir
        # callback do modo "missao rapida": (chave_da_missao, nome)
        self.ao_missao = ao_missao
        # callback das cartas do Void (15.3): (nome, peca)
        self.ao_cartas = ao_cartas
        # callback do pet do Sistema de Recompensa (20): (nome)
        self.ao_pet = ao_pet
        # propriedades do Void (23): (nome, peca); e o aviso de que a
        # vista trocou (o app poe a barra de guias de volta no topo)
        self.ao_propriedades = ao_propriedades
        self.ao_vista = ao_vista
        # Despertar e Libertacao (edicao rapida, 11/12): (nome)
        self.ao_despertar = ao_despertar
        # "Usar 40" do Void Unificado/Apocalipse (12/12): (nome, coluna,
        # desfazer) — coluna e 'vazio_uni' ou 'vazio_apo'
        self.ao_void40 = ao_void40
        # o clique numa peca com cartas NAO abre a edicao do personagem
        # (o Tk chama os handlers de TODAS as tags do item)
        self._clique_tratado = False
        self.pasta_retratos = pasta_retratos
        self._fotos = {}
        self._fontes = {}
        # Tags EXCLUSIVAS deste card. Se a tag fosse compartilhada ("seta"),
        # o `tag_bind` do ultimo card desenhado atenderia a TODOS os cliques
        # (bug: clicar em editar em qualquer card abria o Zero).
        # O contador global evita colisao caso o `id()` seja reusado pelo GC.
        CardPersonagem._contador += 1
        self.tag = f"card_{CardPersonagem._contador}"
        self.tag_seta = f"seta_{CardPersonagem._contador}"
        # tag dos CHIPS de missao: criada DEPOIS da tag do card, entao tem
        # prioridade no canvas (o clique no chip nao abre a edicao)
        self.tag_missao = f"missao_{CardPersonagem._contador}"
        self.altura = self._calcular_altura()
        self._desenhar()
        self._ligar_clique()

    # ------------------------------------------------ mover / mostrar -----
    def mover_para(self, x, y):
        """Move o card (sem redesenhar) — usado quando o filtro muda."""
        dx = x - self.x0
        dy = y - self.y0
        if abs(dx) < 0.5 and abs(dy) < 0.5:
            return
        for item in getattr(self, "_itens", []):
            try:
                # move TODOS os pontos do item. Antes so o 1o par andava:
                # bastava para texto e imagem (1 ponto), mas o pontinho da
                # pedra (um oval, 2 cantos) esticava ate virar arcos
                # gigantes atravessando a tela
                self.canvas.move(item, dx, dy)
            except tk.TclError:
                pass                      # janela ja fechada
            except Exception:
                falha("mover o card")
        self.x0 = x
        self.y0 = y

    def definir_visivel(self, visivel):
        """Mostra/esconde o card (sem redesenhar)."""
        estado = "normal" if visivel else "hidden"
        for item in getattr(self, "_itens", []):
            try:
                self.canvas.itemconfigure(item, state=estado)
            except tk.TclError:
                pass                      # janela ja fechada
            except Exception:
                falha("mostrar/esconder o card")

    # ------------------------------------------------- clique no card todo --
    def _ligar_clique(self):
        """Clique em QUALQUER parte do card abre a edicao do personagem.

        A tag do card e exclusiva (um por card), entao o binding so vale
        para os itens deste card — os outros 24 cards nao sao afetados.
        """
        if not self.ao_abrir:
            return
        self.canvas.tag_bind(self.tag, "<Button-1>",
                             lambda e, c=self: c._clicar_card())
        self.canvas.tag_bind(self.tag, "<Enter>",
                             lambda e: self.canvas.configure(cursor="hand2"))
        self.canvas.tag_bind(self.tag, "<Leave>",
                             lambda e: self.canvas.configure(cursor=""))
        # cada missao tem a sua tag (para saber qual foi clicada)
        for chave, _rotulo in DUNGEONS:
            tag = f"{self.tag_missao}_{chave}"
            self.canvas.tag_bind(
                tag, "<Button-1>",
                lambda e, c=chave, n=self.dados.get("nome"): self._clicar_missao(c, n))
            self.canvas.tag_bind(tag, "<Enter>",
                                 lambda e: self.canvas.configure(cursor="hand2"))
            self.canvas.tag_bind(tag, "<Leave>",
                                 lambda e: self.canvas.configure(cursor=""))

    def _clicar_card(self):
        if self._clique_tratado:
            self._clique_tratado = False
            return
        self.ao_abrir(self.dados)

    def _clicar_cartas(self, peca):
        """Clique na linha de uma peca do Void: abre a edicao rapida das
        cartas dela (e nao a do personagem)."""
        self._clique_tratado = True
        if self.ao_cartas:
            self.ao_cartas(self.dados.get("nome"), peca)

    @property
    def vista_void(self):
        """'cartas' (Cartas e pedras) ou 'propriedades'."""
        vista = CardPersonagem._vistas.get(str(self.dados.get("nome")))
        return vista if vista in VISTAS_VOID else VISTAS_VOID[0]

    def trocar_vista(self, passo=1):
        """As setas do painel do Void: troca a vista e redesenha o card
        (a altura nao muda, entao a grade nao mexe)."""
        self._clique_tratado = True
        indice = VISTAS_VOID.index(self.vista_void)
        CardPersonagem._vistas[str(self.dados.get("nome"))] = \
            VISTAS_VOID[(indice + passo) % len(VISTAS_VOID)]
        # redesenha DEPOIS do clique: apagar o item no meio do evento
        # impedia o handler do card de rodar (e o proximo clique no card
        # seria ignorado)
        self.canvas.after_idle(self._redesenhar_vista)

    def _redesenhar_vista(self):
        try:
            self.atualizar()
        except tk.TclError:
            return                        # janela ja fechada
        if self.ao_vista:
            try:
                self.ao_vista(self.dados.get("nome"))
            except Exception as erro:
                falha("[Card] avisar a troca de vista", erro)

    def _clicar_propriedades(self, peca):
        """Clique numa peca na vista Propriedades: abre a edicao rapida
        delas (e nao a do personagem)."""
        self._clique_tratado = True
        if self.ao_propriedades:
            self.ao_propriedades(self.dados.get("nome"), peca)

    def _clicar_despertar(self):
        """Clique num bloco DESPERTAR/LIBERTACAO: abre a edicao rapida
        deles (e nao a do personagem)."""
        self._clique_tratado = True
        if self.ao_despertar:
            self.ao_despertar(self.dados.get("nome"))

    def _clicar_pet(self):
        """Clique na faixa do pet: abre a edicao rapida dele (e nao a do
        personagem)."""
        self._clique_tratado = True
        if self.ao_pet:
            self.ao_pet(self.dados.get("nome"))

    def _clicar_missao(self, chave, nome):
        """Clique num chip de missao (so age se o app estiver no modo)."""
        if self.ao_missao:
            self.ao_missao(chave, nome)

    # ---------------------------------------------- desenho no canvas pai --
    def _tag(self, kw):
        """Garante que o item pertenca ao card (tag exclusiva)."""
        tags = tuple(kw.get("tags", ()))
        if self.tag not in tags:
            kw["tags"] = tags + (self.tag,)
        return kw

    def create_text(self, x, y, **kw):
        """Cria um texto no canvas do card.

        ⚠ A fonte NAO e escalada aqui: quem chama ja passa a fonte JA
        escalada (`self.f(...)`). Escalar de novo fazia o texto crescer
        duas vezes (quadrado da escala) -> em telas grandes o texto invadia
        o vizinho e o card ficava ilegivel.
        """
        return self.canvas.create_text(self.x0 + x * self.s, self.y0 + y * self.s,
                                       **self._tag(kw))

    def create_image(self, x, y, **kw):
        return self.canvas.create_image(self.x0 + x * self.s, self.y0 + y * self.s,
                                        **self._tag(kw))

    def create_oval(self, x1, y1, x2, y2, **kw):
        return self.canvas.create_oval(self.x0 + x1 * self.s, self.y0 + y1 * self.s,
                                       self.x0 + x2 * self.s, self.y0 + y2 * self.s,
                                       **self._tag(kw))

    def create_polygon(self, pontos, **kw):
        coords = [self.x0 + v * self.s if k % 2 == 0 else self.y0 + v * self.s
                  for k, v in enumerate(pontos)]
        return self.canvas.create_polygon(*coords, **self._tag(kw))

    def create_line(self, pontos, **kw):
        coords = [self.x0 + v * self.s if k % 2 == 0 else self.y0 + v * self.s
                  for k, v in enumerate(pontos)]
        return self.canvas.create_line(*coords, **self._tag(kw))

    def create_arc(self, x1, y1, x2, y2, **kw):
        return self.canvas.create_arc(self.x0 + x1 * self.s, self.y0 + y1 * self.s,
                                      self.x0 + x2 * self.s, self.y0 + y2 * self.s,
                                      **self._tag(kw))

    def create_rectangle(self, x1, y1, x2, y2, **kw):
        return self.canvas.create_rectangle(self.x0 + x1 * self.s,
                                            self.y0 + y1 * self.s,
                                            self.x0 + x2 * self.s,
                                            self.y0 + y2 * self.s, **self._tag(kw))

    # ------------------------------------------------------------ helpers --
    def _escala_fonte(self, fonte):
        return (fonte[0], max(1, int(round(fonte[1] * self.s))), fonte[2])

    def f(self, tamanho, peso="normal", familia="Segoe UI"):
        """Fonte ja escalada."""
        return (familia, max(1, int(round(tamanho * self.s))), peso)

    def _img(self, chave, imagem):
        foto = foto_compartilhada(self.canvas, imagem)
        self._fotos[chave] = foto
        return foto

    def _painel(self, cor, largura, altura, raio=12, borda=None, largura_borda=1):
        return _painel(cor, largura * self.s, altura * self.s,
                       radius=raio * self.s, borda=borda,
                       largura_borda=largura_borda)

    def _cabecalho_img(self, cor, largura, altura, raio=14, borda=None):
        return _cabecalho(cor, largura * self.s, altura * self.s,
                           radius=raio * self.s, borda=borda)

    def _fonte_obj(self, fonte):
        if fonte not in self._fontes:
            from tkinter import font as tkfont
            self._fontes[fonte] = tkfont.Font(family=fonte[0], size=fonte[1],
                                              weight=fonte[2])
        return self._fontes[fonte]

    def _largura_texto(self, texto, tamanho=10, peso="bold"):
        return self._fonte_obj(self.f(tamanho, peso)).measure(texto)

    def _texto_contorno(self, x, y, texto, cor_contorno, tamanho=10,
                        peso="bold", anchor="nw", cor_texto=None,
                        familia="Segoe UI", tags=()):
        """Texto com contorno (stroke) na cor — para ficar legivel no fundo."""
        fonte = self.f(tamanho, peso, familia)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1),
                        (-1, -1), (1, -1), (-1, 1), (1, 1)):
            self.create_text(x + dx, y + dy, text=texto,
                             font=fonte, fill=cor_contorno, anchor=anchor,
                             tags=tags)
        return self.create_text(x, y, text=texto, font=fonte,
                                fill=cor_texto or CORES["texto"], anchor=anchor,
                                tags=tags)

    def _texto(self, x, y, texto, tamanho, cor=None, peso="normal", anchor="nw",
               familia="Segoe UI", espaco=None, largura_max=None):
        if espaco is None:
            return self.create_text(x, y, text=texto, font=self.f(tamanho, peso,
                                                                    familia),
                                    fill=cor or CORES["texto"], anchor=anchor)
        # texto com espacamento entre letras (o Tk nao tem tracking)
        fonte = self.f(tamanho, peso, familia)
        medida = self._fonte_obj(fonte)
        caracteres = list(texto)
        if largura_max is not None:
            # corta (com reticencias) para nao invadir o que esta a direita
            while caracteres and self._largura_espacada(caracteres, medida,
                                                        espaco) > largura_max:
                caracteres.pop()
            if caracteres and len(caracteres) < len(texto):
                caracteres = caracteres[:-1] + ["\u2026"]
        cursor = x
        for caractere in caracteres:
            self.create_text(cursor, y, text=caractere, font=fonte,
                             fill=cor or CORES["texto"], anchor=anchor)
            cursor += medida.measure(caractere) / self.s + espaco
        return cursor

    def _largura_espacada(self, caracteres, medida, espaco):
        """Largura do texto espacado, em unidades de DESIGN."""
        if not caracteres:
            return 0
        total = sum(medida.measure(c) for c in caracteres) / self.s
        return total + espaco * (len(caracteres) - 1)

    def _chip(self, x, y, texto, cor_fundo, cor_texto, tamanho=11, padding=8,
              altura=22, radius=11, cor_borda=None, largura_max=None, tags=()):
        """Chip de texto (trunca com reticencias se nao couber em largura_max)."""
        if largura_max:
            # largura_max = largura DISPONIVEL em unidades de DESIGN
            disponivel = (largura_max - padding * 2) * self.s
            medida = self._fonte_obj(self.f(tamanho, "bold"))
            # so coloca reticencia se o texto NAO couber (antes colocava
            # sempre -> "Origem do Caos" virava "Origem do Caos...")
            if medida.measure(texto) > disponivel:
                while texto and medida.measure(texto + "…") > disponivel:
                    texto = texto[:-1]
                if texto:
                    texto += "…"
        largura = self._largura_design(texto, tamanho) + padding * 2
        img = self._img(f"chip_{texto}_{x}_{y}",
                        self._painel(cor_fundo, largura, altura, raio=radius,
                                     borda=cor_borda))
        self.create_image(x, y, anchor="nw", image=img, tags=tags)
        self.create_text(x + largura / 2, y + altura / 2, text=texto,
                         font=self.f(tamanho, "bold"), fill=cor_texto,
                         anchor="center", tags=tags)
        return largura

    # ------------------------------------------------- metricas e medidas --
    def _alt(self, tamanho, peso="normal"):
        """Altura da linha da fonte, em unidades de DESIGN.

        Mede a fonte de verdade (o Tk leva em conta o DPI da tela): assim o
        layout acompanha o texto em QUALQUER escala e em QUALQUER monitor
        (sem texto por cima de texto).
        """
        chave = (tamanho, peso)
        alturas = getattr(self, "_alturas", None)
        if alturas is None:
            alturas = {}
            self._alturas = alturas
        if chave not in alturas:
            alturas[chave] = (self._fonte_obj(self.f(tamanho, peso))
                              .metrics("linespace") / self.s)
        return alturas[chave]

    def _largura_design(self, texto, tamanho=10, peso="bold"):
        """Largura do texto em unidades de DESIGN (nao em px reais)."""
        return self._largura_texto(texto, tamanho, peso) / self.s

    def _cortar(self, texto, tamanho, peso, largura_max):
        """Corta o texto (com reticencias) para caber na largura (px reais)."""
        medida = self._fonte_obj(self.f(tamanho, peso))
        if medida.measure(texto) <= largura_max:
            return texto
        while texto and medida.measure(texto + "\u2026") > largura_max:
            texto = texto[:-1]
        return (texto + "\u2026") if texto else ""

    def _quebrar_linhas(self, texto, tamanho, peso, largura_max):
        """Quebra o texto em linhas que cabem na largura (px reais)."""
        medida = self._fonte_obj(self.f(tamanho, peso))
        linhas = [""]
        for palavra in str(texto).split():
            teste = f"{linhas[-1]} {palavra}".strip()
            if linhas[-1] and medida.measure(teste) > largura_max:
                linhas.append(palavra)
            else:
                linhas[-1] = teste
        return linhas

    # ------------------------------------------------------- calculo altura -
    def _layout(self):
        """Geometria do card em unidades de DESIGN.

        Mesma fonte de verdade do desenho: o card nunca "desanda" e a altura
        final bate com o que foi desenhado.
        """
        alt = self._alt
        L = {}

        # --- cabecalho ---
        L["badge_y"] = 14
        L["badge_h"] = max(alt(17, "bold"), 26)
        L["eyebrow_y"] = L["badge_y"] + L["badge_h"] + 13
        L["titulo_y"] = L["eyebrow_y"] + alt(9, "bold") + 5
        L["titulo_h"] = max(alt(12) + 3, 24)
        L["credito_y"] = L["titulo_y"] + L["titulo_h"] + 14
        # + a area do retrato (que fica abaixo do badge do nome)
        L["alt_cabecalho"] = L["credito_y"] + alt(9) + 33

        # --- faixa de status (15.1), logo abaixo do cabecalho ---
        L["status_y"] = L["alt_cabecalho"] + 12
        L["status_rotulo_h"] = alt(8)
        L["status_valor_h"] = alt(13, "bold")
        L["status_h"] = 8 + L["status_rotulo_h"] + L["status_valor_h"] + 8

        # --- pet do Sistema de Recompensa (20) ---
        L["pet_y"] = L["status_y"] + L["status_h"] + 8
        L["pet_rotulo_h"] = alt(8)
        L["pet_h"] = 7 + L["pet_rotulo_h"] + alt(12, "bold") + 7

        # --- progresso ---
        L["prog_titulo_y"] = L["pet_y"] + L["pet_h"] + 14
        L["painel_y"] = L["prog_titulo_y"] + alt(12, "bold") + 8
        L["stat_rotulo_h"] = alt(8)
        L["stat_valor_h"] = alt(15, "bold")
        L["stat_h"] = L["stat_rotulo_h"] + L["stat_valor_h"]
        L["painel_h"] = 16 + L["stat_h"] + 6 + L["stat_h"] + 12
        L["prog_fim_y"] = L["painel_y"] + L["painel_h"] + 14

        # --- dungeons ---
        L["dung_titulo_y"] = L["prog_fim_y"]
        L["barra_y"] = L["dung_titulo_y"] + alt(13) + 6
        L["barra_h"] = 9
        L["chips_y"] = L["barra_y"] + L["barra_h"] + 12
        L["chip_h"] = max(alt(10, "bold") + 6, 20)
        L["chip_passo"] = L["chip_h"] + 6
        x = MARGEM
        linhas = 1
        for _chave, rotulo in DUNGEONS:
            largura = self._largura_design(rotulo, 10) + 14
            if x + largura > LARGURA - MARGEM:
                x = MARGEM
                linhas += 1
            x += largura + 6
        L["chip_linhas"] = linhas
        L["dung_fim_y"] = (L["chips_y"] + (linhas - 1) * L["chip_passo"]
                           + L["chip_h"] + 12)

        # --- blocos (despertar / liberacao) ---
        L["bloco_h"] = 12 + alt(12, "bold") + 2 + alt(12, "bold") + 12
        L["bloco_titulo_y"] = 12
        L["bloco_texto_y"] = 12 + alt(12, "bold") + 2
        # bloco unico DESPERTAR · LIBERTACAO: titulo, mini-arvore (2 linhas
        # de 36) e o proximo passo inteiro. O espaco e sempre o de 3 linhas
        # (a frase mais longa), para os cards ficarem alinhados entre si
        L["arvore_h"] = 76
        L["bloco_arvore_h"] = (10 + alt(12, "bold") + 4 + L["arvore_h"] + 4
                               + LINHAS_PASSO * alt(11, "bold") + 10)
        L["blocos_fim_y"] = L["dung_fim_y"] + L["bloco_arvore_h"] + 12

        # --- equipamentos ---
        L["eq_titulo_y"] = 10
        L["eq_sub_y"] = 10 + alt(11, "bold") + 2
        # a etiqueta da vista (Cartas e pedras epicas / Propriedades)
        L["eq_vista_y"] = L["eq_sub_y"] + alt(11, "bold") + 5
        L["eq_vista_h"] = max(15, alt(8, "bold") + 4)
        L["eq_pecas_y"] = L["eq_vista_y"] + L["eq_vista_h"] + 6
        L["peca_passo"] = max(alt(9), alt(10, "bold")) + RESPIRO_PECA
        # a barra que troca a vista, no rodape do painel
        L["eq_barra_y"] = (L["eq_pecas_y"] + len(PECAS_VOID) * L["peca_passo"]
                           + 6)
        L["eq_barra_h"] = max(26, alt(8, "bold") + 10)
        L["eq_pecas_h"] = L["eq_barra_y"] + L["eq_barra_h"] + 10
        L["acc_rotulo_y"] = 30
        L["acc_rotulo_h"] = alt(9)
        L["acc_valor_h"] = 2 * alt(9, "bold") + 8
        L["eq_acess_h"] = 30
        acessorios = self.dados.get("acessorios") or {}
        for chave, _rotulo in ACESSORIOS_CARD:
            valor = acessorios.get(chave) or ""
            L["eq_acess_h"] += L["acc_rotulo_h"]
            L["eq_acess_h"] += L["acc_valor_h"] if valor else 8
        L["eq_acess_h"] += 8             # o ultimo nao encosta na borda
        L["eq_h"] = max(L["eq_pecas_h"], L["eq_acess_h"])

        # --- rodape ---
        L["eq_y"] = L["blocos_fim_y"]
        L["rodape_y"] = L["eq_y"] + L["eq_h"] + 12
        L["alt_total"] = L["rodape_y"] + 24 + MARGEM
        return L

    def _calcular_altura(self):
        """Altura final do card (em px reais)."""
        return int(self._layout()["alt_total"] * self.s)

    # ------------------------------------------------------------ desenho --
    def _desenhar(self):
        antes = set(self.canvas.find_all())
        self._fotos.clear()

        # fundo do card
        self.create_image(0, 0, anchor="nw", image=self._img(
            "cartao", self._painel(CORES["cartao"], LARGURA,
                                    self.altura / self.s, raio=14,
                                    borda=CORES["cartao_borda"])))

        self._desenhar_cabecalho()
        self._desenhar_status()
        self._desenhar_pet()
        self._desenhar_progresso()
        self._desenhar_dungeons()
        self._desenhar_blocos()
        self._desenhar_equipamentos()
        self._itens = [i for i in self.canvas.find_all() if i not in antes]

    def atualizar(self, dados=None):
        """Redesenha o card (edicao ao vivo)."""
        self._esconder_titulos()
        if dados is not None:
            self.dados = dados
        # a altura depende dos dados (ex.: um acessorio a mais ocupa mais
        # linhas): sem recalcular, o fundo ficava com a altura antiga e o
        # rodape (Libertacao e a seta) saia para fora do card. Quem chama
        # reposiciona a grade pela altura nova (_reordenar_cards)
        self.altura = self._calcular_altura()
        for item in getattr(self, "_itens", []):
            try:
                self.canvas.delete(item)
            except tk.TclError:
                pass                      # janela ja fechada
            except Exception:
                falha("apagar itens do card")
        self._itens = []
        self._desenhar()

    # --------------------------------------------------------- cabecalho --
    def _desenhar_cabecalho(self):
        dados = self.dados
        lay = self._layout()
        altura = lay["alt_cabecalho"]
        self.create_image(0, 0, anchor="nw", image=self._img(
            "cabecalho", self._cabecalho_img(CORES["cabecalho"], LARGURA, altura,
                                              borda=CORES["cartao_borda"])))

        # retrato (direita) ou placeholder
        self._largura_retrato = 0
        retrato = caminho_retrato(dados.get("nome"), self.pasta_retratos or "")
        if retrato and os.path.exists(retrato):
            try:
                # cabe na AREA FIXA do retrato (mesma para todos)
                img = retrato_pronto(
                    retrato,
                    RETRATO_LARGURA * self.s,
                    (altura - RETRATO_TOPO - 2) * self.s)
                # largura do retrato em unidades de DESIGN
                self._largura_retrato = img.width / self.s
                self.create_image(LARGURA - 2, altura - 2, anchor="se",
                                  image=self._img("retrato", img))
            except Exception:
                falha("desenhar o retrato do card")
        else:
            inicial = (dados.get("nome") or "?")[0].upper()
            self.create_oval(LARGURA - 62, 54, LARGURA - 14, 102,
                             fill=CORES["painel"], outline=CORES["painel_borda"])
            self.create_text(LARGURA - 38, 77, text=inicial,
                             font=self.f(22, "bold"), fill=CORES["fraco"],
                             anchor="center")

        # badge de poder
        poder = dados.get("poder") or 0
        texto_poder = f"{poder:,}".replace(",", ".")
        largura_poder = self._chip(MARGEM, lay["badge_y"], "\u26a1 " + texto_poder,
                                   CORES["painel"], CORES["texto"], tamanho=12,
                                   altura=lay["badge_h"],
                                   radius=lay["badge_h"] / 2)

        # soma Ataque + Ataque Especial "no milhar" (15.1): so aparece
        # quando ha ataque preenchido
        if _inteiro(dados.get("ataque")) + _inteiro(dados.get("ataque_especial")):
            soma = soma_no_milhar(dados.get("ataque"),
                                  dados.get("ataque_especial"))
            self._chip(MARGEM + largura_poder + 6, lay["badge_y"], soma,
                       CORES["chip_violeta"], "#ffffff", tamanho=12,
                       altura=lay["badge_h"], radius=lay["badge_h"] / 2)

        # badge do nome
        nome = dados.get("nome") or "?"
        # em unidades de DESIGN (antes era em px reais e a escala era
        # aplicada de novo: o badge crescia demais em telas grandes)
        largura_nome = self._largura_design(nome, 17)
        self.create_image(LARGURA - MARGEM - largura_nome - 20, lay["badge_y"],
                          anchor="nw",
                          image=self._img(
                              f"nome_{nome}",
                              self._painel("#e9e6f4", largura_nome + 20,
                                           lay["badge_h"], raio=lay["badge_h"] / 2)))
        self.create_text(LARGURA - MARGEM - largura_nome / 2 - 10,
                         lay["badge_y"] + lay["badge_h"] / 2, text=nome,
                         font=self.f(17, "bold"), fill="#1b1730", anchor="center")

        # eyebrow (compacto: nao pode invadir o retrato a direita)
        # a area do retrato e FIXA -> o texto fica igual em todos os cards
        largura_livre = (LARGURA - RETRATO_LARGURA - MARGEM - 8
                         if self._largura_retrato else LARGURA - MARGEM * 2)
        self._texto(MARGEM, lay["eyebrow_y"], "PERSONAGEM DE GRAND CHASE", 9,
                    cor=CORES["fraco"], peso="normal", espaco=1.0,
                    largura_max=largura_livre)

        # titulos (15.2): o mais forte no chip dourado; os outros viram
        # um "+N" ao lado, e passar o mouse nele mostra a lista inteira
        titulos = ler_titulos(dados.get("titulo"))
        if titulos:
            # nao pode invadir o retrato a direita
            largura_max = (LARGURA - RETRATO_LARGURA - MARGEM - 8
                           if self._largura_retrato else LARGURA - MARGEM * 2)
            mais = f"+{len(titulos) - 1}" if len(titulos) > 1 else ""
            largura_mais = (self._largura_design(mais, 11) + 14) if mais else 0
            tag_titulos = f"{self.tag}_titulos"
            largura = self._chip(
                MARGEM, lay["titulo_y"], titulos[0], CORES["dourado"],
                "#241a05", tamanho=11, altura=lay["titulo_h"],
                radius=lay["titulo_h"] / 2,
                largura_max=largura_max - (largura_mais + 6 if mais else 0),
                tags=(tag_titulos,))
            if mais:
                self._chip(MARGEM + largura + 6, lay["titulo_y"], mais,
                           CORES["painel"], CORES["dourado"], tamanho=11,
                           padding=7, altura=lay["titulo_h"],
                           radius=lay["titulo_h"] / 2,
                           cor_borda=CORES["dourado"], tags=(tag_titulos,))
            # a lista aparece passando o mouse em qualquer um dos dois chips
            self._titulos = titulos
            self.canvas.tag_bind(tag_titulos, "<Enter>",
                                 lambda e: self._mostrar_titulos())
            self.canvas.tag_bind(tag_titulos, "<Leave>",
                                 lambda e: self._esconder_titulos())

        # credito
        self._texto(MARGEM, lay["credito_y"], "Arte via Grand Chase Wiki", 9,
                    cor=CORES["fraco"])

    # ---------------------------------------------------- lista de titulos --
    def _mostrar_titulos(self):
        """Balao com TODOS os titulos (o mais forte em dourado), logo abaixo
        do chip. Fica por cima dos outros itens do canvas."""
        titulos = getattr(self, "_titulos", [])
        if not titulos:
            return
        lay = self._layout()
        self._mostrar_balao(MARGEM, lay["titulo_y"] + lay["titulo_h"] + 4,
                            f"T\u00cdTULOS ({len(titulos)})", titulos)

    def _mostrar_balao(self, x, y, cabecalho, linhas, borda=None, cores=None):
        """Balao (em unidades de DESIGN, a partir de x, y) com um cabecalho
        pequeno e as linhas (a 1a em dourado). Fica por cima de tudo e nao
        passa da borda direita do card."""
        self._esconder_titulos()
        tag = f"{self.tag}_balao"
        passo = self._alt(10, "bold") + 3
        alto_cabecalho = self._alt(8) + 6
        largura = max(self._largura_design(t, 10) for t in linhas) + 24
        largura = min(max(largura, 120), LARGURA - MARGEM * 2)
        x = min(x, LARGURA - MARGEM - largura)
        altura = 10 + alto_cabecalho + passo * len(linhas) + 6
        self._fotos["balao"] = ImageTk.PhotoImage(
            self._painel("#1b1930", largura, altura, raio=8,
                         borda=borda or CORES["dourado"]))
        self.canvas.create_image(self.x0 + x * self.s, self.y0 + y * self.s,
                                 anchor="nw", tags=(tag,),
                                 image=self._fotos["balao"])
        self.canvas.create_text(self.x0 + (x + 12) * self.s,
                                self.y0 + (y + 8) * self.s, text=cabecalho,
                                font=self.f(8), fill=CORES["suave"],
                                anchor="nw", tags=(tag,))
        for indice, linha in enumerate(linhas):
            texto = self._cortar(linha, 10, "bold", (largura - 24) * self.s)
            self.canvas.create_text(
                self.x0 + (x + 12) * self.s,
                self.y0 + (y + 8 + alto_cabecalho + indice * passo) * self.s,
                text=texto, font=self.f(10, "bold"),
                fill=(cores[indice] if cores and indice < len(cores)
                      else CORES["dourado"] if indice == 0
                      else CORES["texto"]),
                anchor="nw", tags=(tag,))
        self.canvas.tag_raise(tag)

    def _esconder_titulos(self):
        try:
            self.canvas.delete(f"{self.tag}_balao")
        except tk.TclError:
            pass                          # janela ja fechada

    # ------------------------------------------------------------ status --
    def _desenhar_status(self):
        """Faixa com os 5 status (15.1): ATQ, ESP, CRIT, D.CRIT, COSTAS."""
        dados = self.dados
        lay = self._layout()
        y = lay["status_y"]
        largura = LARGURA - MARGEM * 2
        self.create_image(MARGEM, y, anchor="nw", image=self._img(
            "painel_status", self._painel(CORES["painel"], largura,
                                          lay["status_h"],
                                          borda=CORES["painel_borda"])))
        itens = [
            ("ATQ", abreviar_ataque(dados.get("ataque"))),
            ("ESP", abreviar_ataque(dados.get("ataque_especial"))),
            ("CRIT", formatar_percentual(dados.get("critico"))),
            ("D.CRIT", formatar_percentual(dados.get("dano_critico"))),
            ("COSTAS", formatar_percentual(dados.get("dano_costas"))),
        ]
        coluna = (largura - 8) / len(itens)
        for indice, (rotulo, valor) in enumerate(itens):
            cx = MARGEM + 4 + coluna * (indice + 0.5)
            self.create_text(cx, y + 8, text=rotulo, font=self.f(8),
                             fill=CORES["suave"], anchor="n")
            # "1250,75%" nao cabe em 13: a fonte encolhe ate caber
            tamanho = 13
            while (tamanho > 9 and self._largura_texto(valor, tamanho)
                   > (coluna - 4) * self.s):
                tamanho -= 1
            self.create_text(cx, y + 8 + lay["status_rotulo_h"], text=valor,
                             font=self.f(tamanho, "bold"),
                             fill=CORES["texto"], anchor="n")

    # --------------------------------------------------------------- pet --
    def _patinha(self, cx, cy, cor):
        """Uma patinha (4 dedos + a almofada), centrada em (cx, cy)."""
        self.create_oval(cx - 5, cy - 1, cx + 5, cy + 7, fill=cor, outline="")
        for dx, dy in ((-7.5, -4), (-3, -8), (3, -8), (7.5, -4)):
            self.create_oval(cx + dx - 2.4, cy + dy - 2.6, cx + dx + 2.4,
                             cy + dy + 2.6, fill=cor, outline="")

    def _desenhar_pet(self):
        """Faixa do pet do Sistema de Recompensa (20, opcao B): patinha,
        "PET DE RECOMPENSA", o nome e a temporada num chip. Sem pet, a faixa
        apagada com "Nao tem". Clicar abre a edicao rapida do pet."""
        temporada, nome = ler_pet(self.dados.get("pet"))
        tem = temporada is not None
        lay = self._layout()
        y = lay["pet_y"]
        altura = lay["pet_h"]
        largura = LARGURA - MARGEM * 2
        tag = f"{self.tag}_pet"
        self.create_image(MARGEM, y, anchor="nw", tags=(tag,), image=self._img(
            "painel_pet", self._painel(
                CORES["painel"], largura, altura,
                borda=CORES["painel_borda"] if tem else COR_SEM_PET)))
        self._patinha(MARGEM + 20, y + altura / 2,
                      COR_PET if tem else COR_SEM_PET)
        x_texto = MARGEM + 38
        self.create_text(x_texto, y + 7, text="PET DE RECOMPENSA",
                         font=self.f(8), fill=CORES["fraco"], anchor="nw",
                         tags=(tag,))
        direita = MARGEM + largura - 10
        if tem:
            chip = f"Temp. {temporada}"
            largura_chip = self._largura_design(chip, 10) + 16
            alto_chip = max(self._alt(10, "bold") + 6, 20)
            self._chip(direita - largura_chip, y + (altura - alto_chip) / 2,
                       chip, COR_PET_CHIP[0], COR_PET_CHIP[1], tamanho=10,
                       altura=alto_chip, radius=alto_chip / 2, tags=(tag,))
            espaco = (direita - largura_chip - 8 - x_texto) * self.s
            texto = self._cortar(nome or "Sem nome", 12, "bold", espaco)
            cor = CORES["texto"] if nome else CORES["suave"]
        else:
            texto, cor = "Não tem", CORES["fraco"]
        self.create_text(x_texto, y + 7 + lay["pet_rotulo_h"], text=texto,
                         font=self.f(12, "bold"), fill=cor, anchor="nw",
                         tags=(tag,))
        if self.ao_pet:
            # area clicavel da faixa inteira (como a linha das cartas)
            area = Image.new("RGBA", (max(1, int(largura * self.s)),
                                      max(1, int(altura * self.s))),
                             (0, 0, 0, 0))
            self.create_image(MARGEM, y, anchor="nw", tags=(tag,),
                              image=self._img("area_pet", area))
            self.canvas.tag_bind(tag, "<Enter>",
                                 lambda e: self.canvas.configure(cursor="hand2"))
            self.canvas.tag_bind(tag, "<Button-1>",
                                 lambda e: self._clicar_pet())

    # --------------------------------------------------------- progresso --
    def _void40_colunas(self):
        """{coluna: 'usar' | 'desfazer'} dos Voids com botao (so nos cards
        que sabem usar: na Guilda, o card de outra conta so fica dourado)."""
        if not self.ao_void40:
            return {}
        pendentes = set(self.dados.get("void_desfazer") or ())
        estado = {}
        for coluna in CONTADORES_VOID:
            if coluna in pendentes:
                estado[coluna] = "desfazer"
            elif pode_usar_void(self.dados.get(coluna)):
                estado[coluna] = "usar"
        return estado

    def _clicar_void40(self, coluna, desfazer):
        """Clique no "Usar 40"/"Desfazer": nao abre a edicao do card."""
        self._clique_tratado = True
        if self.ao_void40:
            nome = self.dados.get("nome")
            # depois do clique: o app redesenha o card (apagar o item no
            # meio do evento travava o proximo clique)
            self.canvas.after_idle(lambda: self.ao_void40(nome, coluna, desfazer))

    def _botao_void40(self, cx, y, valor, coluna, estado):
        """O numero vira o botao (modelo B): moldura dourada com brilho; com o
        mouse em cima mostra "\u221240". Logo depois de usar, a moldura fica
        roxa e o mouse mostra "Desfazer"."""
        lay = self._layout()
        desfazer = estado == "desfazer"
        altura = lay["stat_valor_h"] + 2
        largura = max(self._largura_design(valor, 15), self._largura_design(
            "Desfazer" if desfazer else "\u221240", 15 if not desfazer else 11)) + 26
        tag = f"{self.tag_missao}_v40_{coluna}"
        cor, borda = (("#2e2650", CORES["roxo"]) if desfazer
                      else ("#40301a", COR_VOID40))
        self.create_image(cx, y - 1 + altura / 2, anchor="center", tags=(tag,),
                          image=self._img(f"v40_{coluna}", _pilula_brilho(
                              largura * self.s, altura * self.s, cor, borda,
                              brilho=not desfazer, escala=self.s)))
        cor_texto = CORES["roxo"] if desfazer else COR_VOID40
        item = self.create_text(cx, y - 1 + altura / 2, text=valor,
                                font=self.f(15, "bold"), fill=cor_texto,
                                anchor="center", tags=(tag,))
        if not self.ao_void40:
            return
        quando_mouse = (("Desfazer", self.f(11, "bold")) if desfazer
                        else ("\u221240", self.f(15, "bold")))

        def entrar(_e):
            self.canvas.configure(cursor="hand2")
            self.canvas.itemconfigure(item, text=quando_mouse[0], font=quando_mouse[1])

        def sair(_e):
            self.canvas.configure(cursor="")
            self.canvas.itemconfigure(item, text=valor, font=self.f(15, "bold"))

        self.canvas.tag_bind(tag, "<Button-1>",
                             lambda e: self._clicar_void40(coluna, desfazer))
        self.canvas.tag_bind(tag, "<Enter>", entrar)
        self.canvas.tag_bind(tag, "<Leave>", sair)

    def _desenhar_progresso(self):
        dados = self.dados
        lay = self._layout()
        y = lay["prog_titulo_y"]
        self._texto(MARGEM, y, "PROGRESSO DO PERSONAGEM", 12, cor=CORES["roxo"],
                    peso="bold", espaco=1.4)

        y = lay["painel_y"]
        self.create_image(MARGEM, y, anchor="nw", image=self._img(
            "painel_stats", self._painel(CORES["painel"], LARGURA - MARGEM * 2,
                                         lay["painel_h"],
                                         borda=CORES["painel_borda"])))

        andar = _inteiro(dados.get("torre"))
        linha1 = [
            ("TORRE", f"{andar} / {TORRE_MAX}", None),
            ("VOID UNIFICADO", str(dados.get("vazio_uni", 0)), "vazio_uni"),
            ("VOID APOCALIPSE", str(dados.get("vazio_apo", 0)), "vazio_apo"),
        ]
        botoes = self._void40_colunas()
        linha2 = [
            ("N\u00facleos Dimensionais", str(dados.get("nucleos_dimensionais", 0)),
             None),
            ("Fragmento do Vazio Disperso",
             str(dados.get("fragmento_vazio_disperso", 0)), None),
        ]
        largura_util = LARGURA - MARGEM * 2 - 14

        def _linha(estatisticas, py, colunas):
            """Cada coluna fica com a largura do seu rotulo (+ a sobra)."""
            larguras = [self._largura_texto(rotulo, 8) / self.s
                        for rotulo, _v, _c in estatisticas]
            sobra = max(largura_util - sum(larguras), 0) / max(colunas, 1)
            x = MARGEM + 10
            for indice, (rotulo, valor, coluna) in enumerate(estatisticas):
                largura_col = larguras[indice] + sobra
                cx = x + largura_col / 2
                # o rotulo nunca invade o vizinho
                rotulo = self._cortar(rotulo, 8, "normal", largura_col * self.s)
                self.create_text(cx, py, text=rotulo, font=self.f(8),
                                 fill=CORES["suave"], anchor="n")
                if coluna in botoes:
                    self._botao_void40(cx, py + lay["stat_rotulo_h"], valor,
                                       coluna, botoes[coluna])
                else:
                    destaque = pode_usar_void(valor) if coluna else False
                    self.create_text(cx, py + lay["stat_rotulo_h"], text=valor,
                                     font=self.f(15, "bold"),
                                     fill=(CORES["dourado"] if destaque
                                           else CORES["texto"]),
                                     anchor="n")
                x += largura_col

        _linha(linha1, y + 16, 3)
        _linha(linha2, y + 16 + lay["stat_h"] + 6, 2)

    # --------------------------------------------------------- dungeons --
    def _desenhar_dungeons(self):
        dados = self.dados
        lay = self._layout()
        semanais = dados.get("semanais") or {}
        feitos = [chave for chave, _ in DUNGEONS
                  if _verdadeiro(semanais.get(chave))]
        total = len(DUNGEONS)

        y = lay["dung_titulo_y"]
        self.create_text(MARGEM, y, text="Dungeons semanais", font=self.f(13),
                         fill=CORES["suave"], anchor="nw")
        self.create_text(LARGURA - MARGEM, y, text=f"{len(feitos)}/{total}",
                         font=self.f(13, "bold"), fill=CORES["roxo"], anchor="ne")

        y = lay["barra_y"]
        largura = LARGURA - MARGEM * 2
        self.create_image(MARGEM, y, anchor="nw", image=self._img(
            "trilha", self._painel("#2c2745", largura, lay["barra_h"], raio=5)))
        if total:
            preenchimento = max(lay["barra_h"],
                                int(largura * len(feitos) / total))
            self.create_image(MARGEM, y, anchor="nw", image=self._img(
                "preenchimento", self._painel(CORES["roxo_forte"], preenchimento,
                                             lay["barra_h"], raio=5)))

        y = lay["chips_y"]
        x = MARGEM
        for chave, rotulo in DUNGEONS:
            feito = _verdadeiro(semanais.get(chave))
            cor = CORES["chip_verde"] if feito else CORES["chip_vermelho"]
            largura_chip = self._largura_design(rotulo, 10) + 14
            if x + largura_chip > LARGURA - MARGEM:
                x = MARGEM
                y += lay["chip_passo"]
            tag_missao = f"{self.tag_missao}_{chave}"
            self.create_image(x, y, anchor="nw", image=self._img(
                f"dungeon_{chave}", self._painel(cor, largura_chip,
                                                 lay["chip_h"], raio=10)),
                tags=(tag_missao,))
            # o texto recebe contorno na cor da missao (verde = concluida)
            contorno = "#4ade80" if feito else "#fca5a5"
            self._texto_contorno(x + largura_chip / 2, y + lay["chip_h"] / 2,
                                 rotulo, contorno, tamanho=10, anchor="center",
                                 cor_texto="#ffffff", tags=(tag_missao,))
            x += largura_chip + 6

    # ------------------------------------------------------------ blocos --
    def _desenhar_blocos(self):
        """Bloco unico DESPERTAR · LIBERTACAO: mini-arvore, nota e proximo passo."""
        dados = self.dados
        lay = self._layout()
        nome = dados.get("nome")
        estado = arvore.estado(dados.get("libertacao"))
        texto = dados.get("arvore") or ""
        anotada = arvore.anotada(texto)
        inexistente = estado == "INEXISTENTE"
        if anotada:
            nucleos = arvore.ler(texto)
            cont = arvore.contadores(nucleos, estado)
            n_des = _fracao(cont["nucleo"])[0]
            n_lib = cont["libertacao_nucleos"]
            nota = arvore.nota(nucleos, nome, estado)
            passo = arvore.proximo_passo(nucleos, nome, estado)
            if estado != "VERDADEIRO":
                nucleos = nucleos[:arvore.TOTAL_DESPERTAR] + [None] * 9
        else:
            n_des = _fracao(dados.get("nucleo"))[0]
            try:
                n_lib = int(dados.get("libertacao_nucleos") or 0)
            except (TypeError, ValueError):
                n_lib = 0
            nucleos = arvore.de_contadores(dados.get("nucleo"), n_lib)
            nota = None
            passo = "Anote a \u00e1rvore para ver o diagn\u00f3stico"
        n_des = max(0, min(arvore.TOTAL_DESPERTAR, n_des))
        n_lib = max(0, min(9, n_lib))

        y = lay["dung_fim_y"]
        h = lay["bloco_arvore_h"]
        largura = LARGURA - MARGEM * 2
        perfeita = nota == 100
        self.create_image(MARGEM, y, anchor="nw", image=self._img(
            "bloco_arvore", self._painel(
                CORES["painel"], largura, h,
                borda="#1f7a4d" if perfeita else CORES["painel_borda"])))

        # titulo e contagem
        completo = n_des >= arvore.TOTAL_DESPERTAR and (inexistente or n_lib >= 9)
        cor_cont = "#7ef0b0" if completo else CORES["texto"]
        self.create_text(MARGEM + 14, y + 10, text="DESPERTAR \u00b7 LIBERTA\u00c7\u00c3O",
                         font=self.f(12, "bold"), fill=CORES["suave"], anchor="nw")
        contagem = (f"{n_des}/{arvore.TOTAL_DESPERTAR}" if inexistente
                    else f"{n_des}/{arvore.TOTAL_DESPERTAR} \u00b7 {n_lib}/9")
        self.create_text(MARGEM + largura - 14, y + 10, text=contagem,
                         font=self.f(12, "bold"), fill=cor_cont, anchor="ne")

        # mini-arvore (a esquerda) e anel da nota (a direita)
        topo = y + 10 + self._alt(12, "bold") + 4
        largura_arvore = largura - 28 - 62
        self._mini_arvore(MARGEM + 14, topo, largura_arvore, nucleos, nome,
                          anotada, inexistente)
        if nota is not None:
            self._anel_nota(MARGEM + largura - 14 - 25, topo + lay["arvore_h"] / 2,
                            25, nota)

        # proximo passo, inteiro (se um dia passar de 3 linhas, letra menor)
        for tamanho in (11, 10, 9, 8):
            linhas = self._quebrar_linhas(passo, tamanho, "bold",
                                          (largura - 28) * self.s)
            if len(linhas) <= LINHAS_PASSO:
                break
        cor_passo = "#7ef0b0" if passo == "\u00c1rvore perfeita" else CORES["suave"]
        self.create_text(MARGEM + 14, topo + lay["arvore_h"] + 4,
                         text="\n".join(linhas),
                         font=self.f(tamanho, "bold"), fill=cor_passo, anchor="nw")

        if self.ao_despertar:
            # area clicavel do bloco inteiro (como a faixa do pet)
            tag = f"{self.tag}_despertar"
            area = Image.new("RGBA", (max(1, int(largura * self.s)),
                                      max(1, int(h * self.s))), (0, 0, 0, 0))
            self.create_image(MARGEM, y, anchor="nw", tags=(tag,),
                              image=self._img("area_arvore", area))
            self.canvas.tag_bind(tag, "<Enter>",
                                 lambda e: self.canvas.configure(cursor="hand2"))
            self.canvas.tag_bind(tag, "<Button-1>",
                                 lambda e: self._clicar_despertar())

    def _anel_nota(self, cx, cy, raio, nota):
        """Anel com a nota em % (verde quando e 100)."""
        cor = "#22c55e" if nota >= 100 else CORES["roxo_forte"]
        espessura = max(2, round(5 * self.s))
        r = raio - 3
        self.create_oval(cx - r, cy - r, cx + r, cy + r, outline="#2f2b47",
                         width=espessura)
        if nota >= 100:
            self.create_oval(cx - r, cy - r, cx + r, cy + r, outline=cor,
                             width=espessura)
        elif nota > 0:
            self.create_arc(cx - r, cy - r, cx + r, cy + r, start=90,
                            extent=-3.6 * nota, style="arc", outline=cor,
                            width=espessura)
        self.create_text(cx, cy, text=f"{nota}%", font=self.f(10, "bold"),
                         fill=CORES["texto"], anchor="center")

    def _mini_arvore(self, x0, y0, largura, nucleos, personagem, anotada,
                     inexistente):
        """Os 22 nucleos em miniatura, no desenho do jogo
        (arvore.posicoes_na_caixa): o Despertar em arcos e a Libertacao
        saindo do LV1 em diagonal."""
        dim_fill, dim_borda, dim_linha = "#1f1c33", "#35304f", "#2a2640"
        r_principal, r_apoio = 6, 4
        pontos = dict(enumerate(arvore.posicoes_na_caixa(
            x0, y0, largura, self._layout()["arvore_h"], margem=r_principal + 1)))
        ultimo = arvore.TOTAL_DESPERTAR if inexistente else arvore.TOTAL_NUCLEOS
        ligacoes = [(i, i + 1) for i in range(arvore.TOTAL_DESPERTAR - 1)]
        if not inexistente:
            ligacoes += [(i, i + 1) for i in range(arvore.TOTAL_DESPERTAR,
                                                    arvore.TOTAL_NUCLEOS - 1)]
            ligacoes.append((SAIDA_LIBERTACAO, arvore.TOTAL_DESPERTAR))
        for de, para in ligacoes:
            aberto = nucleos[de] is not None and nucleos[para] is not None
            self.create_line([*pontos[de], *pontos[para]],
                             fill="#6f688f" if aberto else dim_linha,
                             width=max(1, round(self.s)))
        for i in range(ultimo):
            n = arvore.NUCLEOS[i]
            pos = nucleos[i]
            px, py = pontos[i]
            r = r_principal if n["tipo"] == "principal" else r_apoio
            losango = [px, py - r, px + r, py, px, py + r, px - r, py]
            if pos is None:
                fill, borda = dim_fill, dim_borda
            elif n["tipo"] == "principal":
                fill = borda = CORES["roxo_forte"]
            elif anotada and pos.get("cor") in CORES_RARIDADE:
                fill = borda = CORES_RARIDADE[pos["cor"]]
            else:
                fill, borda = CORES["painel"], CORES["fraco"]
            self.create_polygon(losango, fill=fill, outline=borda,
                                width=max(1, round(1.5 * self.s)))
            if anotada and pos is not None and pos.get("status"):
                ideal = pos["status"] == arvore.perfeito(personagem, i)
                rd = 2.2
                self.create_oval(px - rd, py - rd, px + rd, py + rd,
                                 fill="#ffffff" if ideal else "#fcd34d",
                                 outline=CORES["fundo"], width=1)

    # ------------------------------------------------------- equipamentos --
    def _desenhar_equipamentos(self):
        dados = self.dados
        lay = self._layout()
        pecas = dados.get("pecas") or {}
        acessorios = dados.get("acessorios") or {}

        largura_esq = 184
        largura_dir = LARGURA - MARGEM * 2 - largura_esq - 10
        altura = lay["eq_h"]
        y = lay["eq_y"]

        # --- equipamentos void ---
        x = MARGEM
        self.create_image(x, y, anchor="nw", image=self._img(
            "painel_pecas", self._painel(CORES["painel"], largura_esq, altura,
                                          borda=CORES["painel_borda"])))
        self.create_text(x + 14, y + lay["eq_titulo_y"], text="\U0001F6E1",
                         font=self.f(11, "bold"), fill=CORES["roxo"], anchor="nw")
        self.create_text(x + 38, y + lay["eq_titulo_y"], text="EQUIPAMENTOS",
                         font=self.f(11, "bold"), fill=CORES["suave"], anchor="nw")
        self.create_text(x + 38, y + lay["eq_sub_y"], text="VOID",
                         font=self.f(11, "bold"), fill=CORES["suave"], anchor="nw")
        propriedades = self.vista_void == "propriedades"
        if propriedades:
            # quantas recomendadas, de 5 por peca
            feitas = sum(recomendadas_na_peca(ler_propriedades(
                pecas.get(normalizar(coluna_propriedades(p))), p))
                for p in PECAS_COM_PROPRIEDADES)
            contagem = (f"{feitas}/"
                        f"{len(PECAS_COM_PROPRIEDADES) * SLOTS_PROPRIEDADES}")
        else:
            completos = sum(1 for chave, _ in PECAS_VOID
                            if _verdadeiro(pecas.get(chave)))
            contagem = f"{completos}/{len(PECAS_VOID)}"
        self.create_text(x + 38 + self._largura_design("VOID", 11) + 7,
                         y + lay["eq_sub_y"] + 1, text=contagem,
                         font=self.f(9), fill=CORES["fraco"], anchor="nw")
        self._desenhar_etiqueta_vista(x + 14, y + lay["eq_vista_y"],
                                      lay["eq_vista_h"], propriedades)
        for indice, (chave, rotulo) in enumerate(PECAS_VOID):
            ok = _verdadeiro(pecas.get(chave))
            py = y + lay["eq_pecas_y"] + indice * lay["peca_passo"]
            ty = py + RESPIRO_PECA / 2      # o texto no meio da linha
            # tem -> check verde | nao tem -> X vermelho
            self.create_text(x + 14, ty, text="\u2713" if ok else "\u2717",
                             font=self.f(10, "bold"),
                             fill=CORES["verde"] if ok else "#fb7185",
                             anchor="nw")
            self.create_text(x + (30 if propriedades else X_NOME_PECA), ty,
                             text=rotulo, font=self.f(9),
                             fill=CORES["texto"] if ok else CORES["fraco"],
                             anchor="nw")
            if propriedades:
                if chave in PECAS_COM_PROPRIEDADES:
                    self._desenhar_propriedades(chave, x, py, largura_esq,
                                                lay["peca_passo"], pecas)
            elif chave in PECAS_COM_CARTAS:
                self._desenhar_cartas(chave, x, py, largura_esq,
                                      lay["peca_passo"], pecas)
        self._desenhar_barra_vista(x + 12, y + lay["eq_barra_y"],
                                   largura_esq - 24, lay["eq_barra_h"],
                                   propriedades)

        # --- acessorios ---
        x2 = x + largura_esq + 10
        self.create_image(x2, y, anchor="nw", image=self._img(
            "painel_acess", self._painel(CORES["painel"], largura_dir, altura,
                                          borda=CORES["painel_borda"])))
        self.create_text(x2 + 12, y + lay["eq_titulo_y"], text="\U0001F48D",
                         font=self.f(11, "bold"), fill=CORES["roxo"], anchor="nw")
        self.create_text(x2 + 36, y + lay["eq_titulo_y"], text="ACESS\u00d3RIOS",
                         font=self.f(11, "bold"), fill=CORES["suave"], anchor="nw")
        ay = y + lay["acc_rotulo_y"]
        for chave, rotulo in ACESSORIOS_CARD:
            valor = acessorios.get(chave) or ""
            self.create_text(x2 + 12, ay, text=rotulo, font=self.f(9),
                             fill=CORES["fraco"], anchor="nw")
            ay += lay["acc_rotulo_h"]
            if valor:
                self._valor_acessorio(x2 + 12, ay, valor, largura_dir - 24,
                                      cor=cor_do_acessorio(chave, valor))
                ay += lay["acc_valor_h"]
            else:
                ay += 8

        # --- rodape ---
        y = lay["rodape_y"]
        libertacao = dados.get("libertacao") or ""
        self.create_text(MARGEM, y, text="Liberta\u00e7\u00e3o:", font=self.f(11),
                         fill=CORES["suave"], anchor="nw")
        largura_rotulo = self._largura_texto("Liberta\u00e7\u00e3o:", 11, "normal")
        self.create_text(MARGEM + largura_rotulo + 6, y, text=libertacao or "-",
                         font=self.f(11, "bold"), fill=CORES["texto"], anchor="nw")

        tamanho = 30
        bx = LARGURA - MARGEM - tamanho
        by = y - 7
        self.create_image(bx, by, anchor="nw", image=self._img(
            "seta", self._painel(CORES["painel"], tamanho, tamanho, raio=10,
                                 borda=CORES["painel_borda"])),
            tags=(self.tag, self.tag_seta))
        self.create_text(bx + tamanho / 2, by + tamanho / 2, text="\u2192",
                         font=self.f(15, "bold"), fill=CORES["roxo"], anchor="center",
                         tags=(self.tag, self.tag_seta))
        if self.ao_abrir:
            self.canvas.tag_bind(self.tag_seta, "<Button-1>",
                                 lambda e, c=self: c.ao_abrir(c.dados))
            self.canvas.tag_bind(self.tag_seta, "<Enter>",
                                 lambda e: self.canvas.configure(cursor="hand2"))
            self.canvas.tag_bind(self.tag_seta, "<Leave>",
                                 lambda e: self.canvas.configure(cursor=""))

    def _desenhar_etiqueta_vista(self, x, y, altura, propriedades):
        """A etiqueta que diz qual vista o painel do Void esta mostrando.
        Clicar nela tambem troca a vista."""
        texto = TITULOS_VISTA["propriedades" if propriedades else "cartas"]
        largura = self._largura_design(texto, 8) + 16
        tag = f"{self.tag}_etiqueta"
        self.create_image(x, y, anchor="nw", tags=(tag,),
                          image=self._img(f"etiqueta_{texto}", self._painel(
                              "#2a2440", largura, altura, raio=7)))
        self.create_text(x + largura / 2, y + altura / 2, text=texto,
                         font=self.f(8, "bold"), fill=CORES["roxo"],
                         anchor="center", tags=(tag,))
        self._ligar_troca_vista(tag, 1, propriedades, y + altura + 4)

    def _desenhar_barra_vista(self, x, y, largura, altura, propriedades):
        """A barra do rodape do painel do Void: ‹ VER ... ›, com o
        nome da vista que o clique abre. O ‹ volta (tag _vista_0); o
        resto da barra avanca (tag _vista_1)."""
        destino = TITULOS_VISTA["cartas" if propriedades else "propriedades"]
        avancar, voltar = f"{self.tag}_vista_1", f"{self.tag}_vista_0"
        self.create_image(x, y, anchor="nw", tags=(avancar,),
                          image=self._img("barra_vista", self._painel(
                              "#3b2f6b", largura, altura, raio=8,
                              borda=CORES["roxo_forte"])))
        self.create_text(x + largura / 2, y + altura / 2,
                         text=f"VER {destino}", font=self.f(8, "bold"),
                         fill="#ffffff", anchor="center", tags=(avancar,))
        self.create_text(x + largura - 12, y + altura / 2 - 2, text="›",
                         font=self.f(16, "bold"), fill="#ffffff",
                         anchor="center", tags=(avancar,))
        # a ponta do ‹: area transparente por cima da barra
        lado = 26
        area = Image.new("RGBA", (max(1, int(lado * self.s)),
                                  max(1, int(altura * self.s))), (0, 0, 0, 0))
        self.create_image(x, y, anchor="nw", tags=(voltar,),
                          image=self._img("area_vista_0", area))
        self.create_text(x + 12, y + altura / 2 - 2, text="‹",
                         font=self.f(16, "bold"), fill="#ffffff",
                         anchor="center", tags=(voltar,))
        self._ligar_troca_vista(avancar, 1, propriedades, y + altura + 4)
        self._ligar_troca_vista(voltar, -1, propriedades, y + altura + 4)

    def _ligar_troca_vista(self, tag, passo, propriedades, y_balao):
        dica = ("Propriedades · clique para voltar a Cartas e pedras"
                if propriedades else
                "Cartas e pedras · clique para ver as Propriedades")
        self.canvas.tag_bind(tag, "<Button-1>",
                             lambda e, p=passo: self.trocar_vista(p))
        self.canvas.tag_bind(
            tag, "<Enter>",
            lambda e: (self.canvas.configure(cursor="hand2"),
                       self._mostrar_balao(MARGEM + 6, y_balao, "VISTA",
                                           [dica], borda=CORES["roxo"])))
        self.canvas.tag_bind(tag, "<Leave>",
                             lambda e: (self.canvas.configure(cursor=""),
                                        self._esconder_titulos()))

    def _desenhar_propriedades(self, peca, x, py, largura, passo, pecas):
        """Os 5 quadradinhos das propriedades da peca (23), na cor da
        RARIDADE, com a bolinha branca (como na pedra) quando a
        propriedade e recomendada; vazado = slot vazio. Passar o mouse
        mostra a lista; clicar abre a edicao rapida."""
        slots = ler_propriedades(
            pecas.get(normalizar(coluna_propriedades(peca))), peca)
        lado, vao = 9, 4
        topo = py + (passo - lado) / 2
        inicio = (x + largura - 12 - SLOTS_PROPRIEDADES * lado
                  - (SLOTS_PROPRIEDADES - 1) * vao)
        tag = f"{self.tag}_prop_{peca}"
        # area da linha inteira: uma imagem transparente (por baixo dos
        # quadradinhos, para o pontinho ficar visivel)
        area = Image.new("RGBA", (max(1, int((largura - 12) * self.s)),
                                  max(1, int(passo * self.s))), (0, 0, 0, 0))
        self.create_image(x + 6, py - 1, anchor="nw", tags=(tag,),
                          image=self._img(f"area_prop_{peca}", area))
        linhas, cores = [], []
        for indice, slot in enumerate(slots):
            qx = inicio + indice * (lado + vao)
            if slot is None:
                cor, borda = CORES["painel"], CORES["fraco"]
            else:
                chave, valor = slot
                raridade = raridade_da_propriedade(chave, valor, peca)
                cor = borda = CORES_RARIDADE[raridade]
                texto = (f"{NOMES_PROPRIEDADES[chave]} +"
                         f"{formatar_propriedade(chave, valor)}  \u00b7  "
                         f"{NOMES_RARIDADES[raridade]}")
                if not recomendada(chave):
                    texto += " \u00b7 n\u00e3o recomendada"
                linhas.append(texto)
                cores.append(cor)
            self.create_image(qx, topo, anchor="nw", tags=(tag,),
                              image=self._img(
                                  f"prop_{peca}_{indice}",
                                  self._painel(cor, lado, lado, raio=2,
                                               borda=borda)))
            if slot is not None and recomendada(slot[0]):
                raio = 2.5
                cx, cy = qx + lado - 1, topo + 1
                self.create_oval(cx - raio, cy - raio, cx + raio, cy + raio,
                                 fill="#ffffff", outline=CORES["fundo"],
                                 width=max(1, round(self.s)), tags=(tag,))
        if not linhas:
            linhas = ["Nenhuma propriedade informada"]
            cores = [CORES["suave"]]
        nome = dict(PECAS_VOID).get(peca, peca)
        recomendadas = recomendadas_na_peca(slots)
        self.canvas.tag_bind(
            tag, "<Enter>",
            lambda e: (self.canvas.configure(
                           cursor="hand2" if self.ao_propriedades else ""),
                       self._mostrar_balao(
                           x + 6, py + passo + 2,
                           f"PROPRIEDADES \u00b7 {nome.upper()} \u00b7 "
                           f"{recomendadas}/5 recomendadas",
                           linhas, borda=CORES["roxo"], cores=cores)))
        self.canvas.tag_bind(tag, "<Leave>", lambda e: self._esconder_titulos())
        self.canvas.tag_bind(tag, "<Button-1>",
                             lambda e, p=peca: self._clicar_propriedades(p))

    def _desenhar_cartas(self, peca, x, py, largura, passo, pecas):
        """Os 4 quadradinhos das cartas da peca (15.3), alinhados a direita:
        verde = carta que da status; vermelho = "Outra"; vazado = vazio.
        A linha inteira e clicavel (abre a edicao rapida)."""
        slots = ler_cartas(pecas.get(coluna_banco_cartas(peca)))
        lado = 9
        vao = 3
        topo = py + (passo - lado) / 2
        inicio = x + largura - 12 - SLOTS_CARTAS * lado - (SLOTS_CARTAS - 1) * vao
        tag = f"{self.tag}_cartas_{peca}"
        for indice, carta in enumerate(slots):
            estado = estado_da_carta(carta)
            qx = inicio + indice * (lado + vao)
            if estado == "status":
                cor, borda = CORES["verde"], CORES["verde"]
            elif estado == "outra":
                cor, borda = CORES["vermelho"], CORES["vermelho"]
            else:
                cor, borda = CORES["painel"], CORES["fraco"]
            self.create_image(qx, topo, anchor="nw", tags=(tag,),
                              image=self._img(
                                  f"carta_{peca}_{indice}",
                                  self._painel(cor, lado, lado, raio=2,
                                               borda=borda)))
        # area clicavel da linha inteira: uma imagem transparente por cima
        # (um retangulo sem preenchimento so responde na borda)
        area = Image.new("RGBA", (max(1, int((largura - 12) * self.s)),
                                  max(1, int(passo * self.s))), (0, 0, 0, 0))
        self.create_image(x + 6, py - 1, anchor="nw", tags=(tag,),
                          image=self._img(f"area_cartas_{peca}", area))
        self.canvas.tag_bind(tag, "<Enter>",
                             lambda e: self.canvas.configure(cursor="hand2"))
        self.canvas.tag_bind(tag, "<Button-1>",
                             lambda e, p=peca: self._clicar_cartas(p))
        # a pedra (16): por cima da area clicavel, para o mouse "ver" o chip
        self._desenhar_pedra(peca, x, py, passo, pecas, tag)

    def _desenhar_pedra(self, peca, x, py, passo, pecas, tag_linha):
        """Chip do nivel da pedra antes do nome da peca, na cor do NIVEL
        (+18 vermelho, +17 dourado, +11 a +16 verde, +0 a +10 cinza; ver
        CORES_PEDRA); vazado = pedra nao informada. Passar o mouse mostra
        o status; clicar abre a edicao rapida (como a linha). Com o status
        MAIS FORTE da peca, um pontinho branco no canto de cima do chip."""
        nivel, status = ler_pedra(pecas.get(normalizar(coluna_pedra(peca))))
        cor_nivel = cor_da_pedra(nivel)
        if cor_nivel:
            fundo, cor = CORES_PEDRA[cor_nivel]
            borda = None
        else:
            fundo, borda, cor = CORES["painel"], CORES["fraco"], CORES["fraco"]
        largura, altura = X_NOME_PECA - 36, max(12, passo - 3 - RESPIRO_PECA)
        topo = py + (passo - altura) / 2 - 1
        tag = f"{self.tag}_pedra_{peca}"
        self.create_image(x + 30, topo, anchor="nw", tags=(tag, tag_linha),
                          image=self._img(f"pedra_{peca}", self._painel(
                              fundo, largura, altura, raio=4, borda=borda)))
        self.create_text(x + 30 + largura / 2, topo + altura / 2,
                         text=f"+{nivel}" if nivel is not None else "\u2013",
                         font=self.f(8, "bold"), fill=cor, anchor="center",
                         tags=(tag, tag_linha))
        if nivel is None:
            return
        forte = status_forte(peca, status)
        if forte:
            # o selo: pontinho branco com contorno escuro, no canto de cima
            raio = 3
            cx, cy = x + 30 + largura - 1, topo + 1
            self.create_oval(cx - raio, cy - raio, cx + raio, cy + raio,
                             fill="#ffffff", outline=CORES["fundo"],
                             width=max(1, round(self.s)),
                             tags=(tag, tag_linha))
        linhas = [f"+{nivel}  \u00b7  {status}"]
        if forte:
            linhas.append("\u25cf status mais forte")
        nome = dict(PECAS_VOID).get(peca, peca)
        self.canvas.tag_bind(
            tag, "<Enter>",
            lambda e: self._mostrar_balao(
                x + 30, py + passo + 2, f"PEDRA \u00b7 {nome.upper()}",
                linhas,
                borda=CORES_PEDRA[cor_nivel][0]))
        self.canvas.tag_bind(tag, "<Leave>", lambda e: self._esconder_titulos())

    def _valor_acessorio(self, x, y, valor, largura_max, cor=None):
        """Chip do acessorio: texto quebrando em ate 2 linhas, com a cor da
        regra do usuario (e contorno para ficar legivel)."""
        lay = self._layout()
        fonte = self.f(9, "bold")
        palavras = valor.split()
        linhas = []
        atual = ""
        for palavra in palavras:
            teste = (atual + " " + palavra).strip()
            if self._fonte_obj(fonte).measure(teste) <= largura_max - 12 or not atual:
                atual = teste
            else:
                linhas.append(atual)
                atual = palavra
        if atual:
            linhas.append(atual)
        if len(linhas) > 2:
            # nao cabe em 2 linhas: corta a 2a com reticencias (antes o
            # resto sumia sem aviso: "Colar do Julgamento")
            linhas = [linhas[0], self._cortar(
                " ".join(linhas[1:]), 9, "bold", largura_max - 12)]
        linhas = linhas[:2]
        altura = lay["acc_valor_h"]
        borda = cor or "#6d28d9"
        self.create_image(x, y, anchor="nw", image=self._img(
            f"acc_{valor}", self._painel("#221a3d", largura_max, altura, raio=8,
                                         borda=borda)))
        passo = self._alt(9, "bold") + 2
        for indice, linha in enumerate(linhas):
            if cor:
                self._texto_contorno(x + 8, y + 4 + indice * passo, linha, cor,
                                     tamanho=9, peso="bold")
            else:
                self.create_text(x + 8, y + 4 + indice * passo, text=linha,
                                 font=fonte, fill="#d9c8ff", anchor="nw")
        return altura


# --------------------------------------------------------------------- PIL --
def _painel(cor, largura, altura, radius=12, borda=None, largura_borda=1):
    """Imagem RGBA de um painel arredondado."""
    largura = max(2, int(largura))
    altura = max(2, int(altura))
    cor = cor.lstrip("#")
    rgb = tuple(int(cor[i:i + 2], 16) for i in (0, 2, 4))
    img = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    desenho = ImageDraw.Draw(img)
    if borda:
        borda = borda.lstrip("#")
        rgb_borda = tuple(int(borda[i:i + 2], 16) for i in (0, 2, 4))
        desenho.rounded_rectangle((0, 0, largura - 1, altura - 1), radius=radius,
                                  fill=rgb + (255,), outline=rgb_borda + (255,),
                                  width=largura_borda)
    else:
        desenho.rounded_rectangle((0, 0, largura - 1, altura - 1), radius=radius,
                                  fill=rgb + (255,))
    return img


def _cabecalho(cor, largura, altura, radius=14, borda=None):
    """Painel com os cantos de cima arredondados."""
    largura = max(2, int(largura))
    altura = max(2, int(altura))
    cor = cor.lstrip("#")
    rgb = tuple(int(cor[i:i + 2], 16) for i in (0, 2, 4))
    img = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    desenho = ImageDraw.Draw(img)
    cantos = (True, True, False, False)
    if borda:
        borda = borda.lstrip("#")
        rgb_borda = tuple(int(borda[i:i + 2], 16) for i in (0, 2, 4))
        desenho.rounded_rectangle((0, 0, largura - 1, altura - 1), radius=radius,
                                  fill=rgb + (255,), outline=rgb_borda + (255,),
                                  width=1, corners=cantos)
    else:
        desenho.rounded_rectangle((0, 0, largura - 1, altura - 1), radius=radius,
                                  fill=rgb + (255,), corners=cantos)
    return img
