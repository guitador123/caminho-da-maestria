"""Regras da arvore do Despertar e da Libertacao (modulo puro, sem Tk nem banco).

Formato no banco: 22 campos separados por '|', na ordem de NUCLEOS.
  vazio = bloqueado | '1' = principal desbloqueado | '+' = apoio desbloqueado
  sem dados | 'status:valor:cor' = apoio anotado (valor com ponto).
"""
import math

from dados_app import NOMES_RARIDADES, _verdadeiro

COLUNA_ARVORE = "arvore_despertar"
TOTAL_DESPERTAR = 13
TOTAL_NUCLEOS = 22
SAIDA_LIBERTACAO = 4           # a Libertacao sai do LV1 (indice 4)
ORDEM_RARIDADE = ["comum", "raro", "epico", "lendario", "ancestral"]
EPICOS_OU_MAIS = ("epico", "lendario", "ancestral")
PONTOS_RARIDADE = {"comum": 0, "raro": 1, "epico": 2, "lendario": 3, "ancestral": 4}

_DESPERTAR_VALORES = ["Ataque +50", "Ataque +100", "Ataque +150", "Ataque +200"]
_DESPERTAR_ROTULOS = ["Habilidade", "LV1", "LV2", "LV3"]
_LIBERTACAO_VALORES = ["Ataque +50", "Ataque +50", "Ataque +75", "Ataque +75", "Ataque +200"]


def _montar_nucleos():
    itens = []
    for p in range(4):
        rotulo = _DESPERTAR_ROTULOS[p]
        itens.append({"secao": "despertar", "tipo": "principal", "rotulo": rotulo,
                      "valor": _DESPERTAR_VALORES[p], "lista": None, "posicao": None,
                      "depois_de": None})
        if p < 3:
            for pos, lista in enumerate("ABC", start=1):
                itens.append({"secao": "despertar", "tipo": "apoio", "rotulo": None,
                              "valor": None, "lista": lista, "posicao": pos,
                              "depois_de": rotulo})
    listas_apoio = [("A", 1), ("B", 2), ("A", 1), ("B", 2)]
    for p in range(5):
        rotulo = f"Libertação {p + 1}"
        itens.append({"secao": "libertacao", "tipo": "principal", "rotulo": rotulo,
                      "valor": _LIBERTACAO_VALORES[p], "lista": None, "posicao": None,
                      "depois_de": None})
        if p < 4:
            lista, pos = listas_apoio[p]
            itens.append({"secao": "libertacao", "tipo": "apoio", "rotulo": None,
                          "valor": None, "lista": lista, "posicao": pos,
                          "depois_de": rotulo})
    return itens


NUCLEOS = _montar_nucleos()

# (chave, nome, minimo, maximo, percentual)
LISTAS = {
    "A": [
        ("ataque", "Ataque", 104, 500, False),
        ("defesa", "Defesa", 152, 350, False),
        ("hp", "HP", 152, 350, False),
        ("ataque_especial", "Ataque Especial", 107, 800, False),
        ("defesa_especial", "Defesa Especial", 164, 560, False),
        ("recuperacao_hp", "Recuperação de HP", 3.12, 15.00, True),
        ("recuperacao_mp_ap", "Recuperação de MP/AP", 1.05, 6.00, True),
        ("resistencia_contaminacao", "Resistência a Contaminação", 1.04, 5.00, True),
    ],
    "B": [
        ("chance_critico", "Aumento da Chance de Crítico", 1.52, 3.50, True),
        ("dano_critico", "Dano Crítico", 10.17, 27.00, True),
        ("dano_costas", "Dano de Ataque pelas Costas", 1.04, 5.00, True),
        ("chance_lanca_infernal", "Chance de Lança Infernal", 0.53, 3.50, True),
        ("dano_lanca_infernal", "Dano da Lança Infernal", 119, 2000, False),
        ("absorcao_hp", "Absorção de HP", 103, 400, False),
        ("absorcao_mp_ap", "Absorção de MP/AP", 103, 400, False),
        ("resistencia_contaminacao", "Resistência a Contaminação", 1.04, 5.00, True),
    ],
    "C": [
        ("dano_todas_habilidades", "Dano de Todas as Habilidades", 1.02, 3.00, True),
        ("dano_habilidade_normal", "Dano de Habilidade Normal", 1.03, 4.00, True),
        ("dano_habilidade_4a_barra", "Dano de Habilidade de 4ª Barra", 1.06, 7.00, True),
        ("dano_habilidade_despertar", "Dano de Habilidade de Despertar", 1.09, 10.00, True),
        ("dano_chefes", "Dano Causado a Chefes", 1.04, 5.00, True),
        ("reducao_dano_chefes", "Redução de Dano de Chefes", 1.04, 5.00, True),
        ("recuperacao_mp_mascote", "Recuperação de MP de Mascote", 1.03, 4.00, True),
        ("resistencia_contaminacao", "Resistência a Contaminação", 1.04, 5.00, True),
    ],
}

# perfeito por posicao (1 = lista A, 2 = lista B, 3 = lista C)
_PERFEITO_PADRAO = {1: "ataque_especial", 2: "dano_critico", 3: "dano_chefes"}
EXCECOES_PERFEITO = {
    "Jin": {3: "dano_habilidade_4a_barra"},
    "Zero": {3: "dano_habilidade_4a_barra"},
    "Ereb": {3: "dano_habilidade_4a_barra"},
}


def _info(lista, status):
    for item in LISTAS[lista]:
        if item[0] == status:
            return item
    return None


def nome_status(chave):
    """Nome de tela de um status (acha em qualquer lista)."""
    for itens in LISTAS.values():
        for item in itens:
            if item[0] == chave:
                return item[1]
    return str(chave)


def perfeito(personagem, indice):
    """Chave do status perfeito do apoio 'indice' (None nos principais)."""
    n = NUCLEOS[indice]
    if n["tipo"] != "apoio":
        return None
    pos = n["posicao"]
    return EXCECOES_PERFEITO.get(personagem, {}).get(pos) or _PERFEITO_PADRAO[pos]


def _principal_aberto():
    return {"apoio": False}


def _apoio_sem_dados():
    return {"apoio": True, "status": None, "valor": None, "cor": None}


def _numero(texto):
    try:
        v = float(str(texto).strip().replace(",", "."))
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _ler_apoio(campo, lista):
    partes = campo.split(":")
    if len(partes) != 3:
        return _apoio_sem_dados()
    status, valor_txt, cor = (p.strip() for p in partes)
    info = _info(lista, status)
    valor = _numero(valor_txt)
    # cor vazia = status e valor conhecidos, cor ainda nao (a leitura do
    # jogo achou o texto mas nao a raridade): o dado nao se perde
    if cor == "":
        cor = None
    if info is None or valor is None or (cor is not None and cor not in NOMES_RARIDADES):
        return _apoio_sem_dados()
    if not (0 < valor <= info[3]):
        return _apoio_sem_dados()
    return {"apoio": True, "status": status, "valor": valor, "cor": cor}


def texto_limpo(texto):
    """Texto cru da coluna; None, NaN (celula vazia do pandas) e "nan"/"none" viram ""."""
    if texto is None or (isinstance(texto, float) and math.isnan(texto)):
        return ""
    texto = str(texto).strip()
    return "" if texto.lower() in ("nan", "none") else texto


def estado(valor):
    """O Estado da Libertacao de qualquer valor cru (texto, bool, NaN...):
    'VERDADEIRO', 'INEXISTENTE' ou 'FALSO' (vazio/desconhecido = FALSO)."""
    if _verdadeiro(valor):
        return "VERDADEIRO"
    if texto_limpo(valor).upper() == "INEXISTENTE":
        return "INEXISTENTE"
    return "FALSO"


_normalizar_estado = estado


def ler(texto):
    """Texto do banco -> 22 posicoes (None = bloqueado). Nunca levanta erro."""
    campos = texto_limpo(texto).split("|")
    campos = (campos + [""] * TOTAL_NUCLEOS)[:TOTAL_NUCLEOS]
    saida = []
    for campo, n in zip(campos, NUCLEOS):
        campo = campo.strip()
        if not campo:
            saida.append(None)
        elif n["tipo"] == "principal":
            saida.append(_principal_aberto())
        else:
            saida.append(_ler_apoio(campo, n["lista"]))
    return saida


def _formatar_valor(valor):
    return f"{float(valor):.2f}".rstrip("0").rstrip(".")


def juntar(nucleos):
    """O inverso de ler()."""
    campos = []
    for pos in list(nucleos)[:TOTAL_NUCLEOS]:
        if pos is None:
            campos.append("")
        elif not pos.get("apoio"):
            campos.append("1")
        elif pos.get("status") and pos.get("valor") is not None:
            campos.append(f"{pos['status']}:{_formatar_valor(pos['valor'])}:{pos.get('cor') or ''}")
        else:
            campos.append("+")
    campos += [""] * (TOTAL_NUCLEOS - len(campos))
    return "|".join(campos)


def anotada(texto):
    return any(p is not None for p in ler(texto))


def _faixa(indice):
    return (0, TOTAL_DESPERTAR) if indice < TOTAL_DESPERTAR else (TOTAL_DESPERTAR, TOTAL_NUCLEOS)


def _abrir(lista, de, ate):
    for i in range(de, ate):
        if lista[i] is None:
            lista[i] = (_principal_aberto() if NUCLEOS[i]["tipo"] == "principal"
                        else _apoio_sem_dados())


def marcar(nucleos, indice, desbloqueado):
    """Desbloqueio em ordem dentro da secao. Devolve uma lista nova."""
    novo = [dict(p) if p is not None else None for p in nucleos]
    inicio, fim = _faixa(indice)
    if desbloqueado:
        if indice >= TOTAL_DESPERTAR:
            # a Libertacao sai do LV1: abre o caminho ate la
            _abrir(novo, 0, SAIDA_LIBERTACAO + 1)
            inicio = TOTAL_DESPERTAR
        for i in range(inicio, indice + 1):
            if novo[i] is None:
                novo[i] = (_principal_aberto() if NUCLEOS[i]["tipo"] == "principal"
                           else _apoio_sem_dados())
    else:
        for i in range(indice, fim):
            novo[i] = None
    return novo


def _numero_para_validar(valor):
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        v = float(valor)
        return v if math.isfinite(v) else None
    return _numero(valor)


def _fmt_limite(x):
    return f"{x:.2f}".replace(".", ",") if isinstance(x, float) else str(int(x))


def validar_apoio(indice, status, valor, cor):
    """Mensagem de erro em pt-BR, ou None se estiver certo."""
    n = NUCLEOS[indice]
    if n["tipo"] != "apoio":
        return "Este núcleo não tem status."
    if not status:
        return "Escolha o status."
    info = _info(n["lista"], status)
    if info is None:
        return "Esse status não existe nessa posição."
    v = _numero_para_validar(valor)
    if v is None:
        return "Digite o valor."
    _, nome, _mini, maxi, perc = info
    if v <= 0:
        return "Escreva um valor maior que 0."
    if v > maxi:
        suf = "%" if perc else ""
        return f"O valor de {nome} vai até {_fmt_limite(maxi)}{suf}."
    if cor not in NOMES_RARIDADES:
        return "Escolha a cor do núcleo."
    return None


def _libertacao_conta(estado):
    return _normalizar_estado(estado) == "VERDADEIRO"


def contadores(nucleos, estado):
    estado = _normalizar_estado(estado)
    des = nucleos[:TOTAL_DESPERTAR]
    lib = nucleos[TOTAL_DESPERTAR:TOTAL_NUCLEOS]

    def epicos(parte):
        return sum(1 for p in parte
                   if p is not None and p.get("apoio") and p.get("cor") in EPICOS_OU_MAIS)

    abertos_lib = sum(1 for p in lib if p is not None)
    return {
        "nucleo": f"{sum(1 for p in des if p is not None)} / {TOTAL_DESPERTAR}",
        "nucleos_epicos": f"{epicos(des)} / 9",
        "libertacao_nucleos": abertos_lib if _libertacao_conta(estado) else 0,
        "libertacao_epicos": epicos(lib) if _libertacao_conta(estado) else 0,
    }


def _indices_ativos(estado):
    """Posicoes que contam na nota/passo: Despertar + Libertacao se feita."""
    if _libertacao_conta(estado):
        return list(range(TOTAL_NUCLEOS))
    return list(range(TOTAL_DESPERTAR))


def _total_pontos(estado):
    # estado INEXISTENTE: a Libertacao nao existe e nao pune; FALSO: ainda vale
    n_idx = TOTAL_DESPERTAR if estado == "INEXISTENTE" else TOTAL_NUCLEOS
    apoios = sum(1 for i in range(n_idx) if NUCLEOS[i]["tipo"] == "apoio")
    return n_idx + apoios * 5


def nota(nucleos, personagem, estado):
    estado = _normalizar_estado(estado)
    pontos = 0
    for i in _indices_ativos(estado):
        p = nucleos[i]
        if p is None:
            continue
        pontos += 1
        if p.get("apoio") and p.get("status") and p["status"] == perfeito(personagem, i):
            pontos += 1 + PONTOS_RARIDADE.get(p.get("cor"), 0)
    return pontos * 100 // _total_pontos(estado)


def _ordinal_apoio(indice):
    n = NUCLEOS[indice]
    return n["posicao"] if n["secao"] == "despertar" else 1


def _da_do(rotulo):
    return "da" if rotulo.startswith(("Habilidade", "Libertação")) else "do"


def _onde(indice):
    n = NUCLEOS[indice]
    return f"{_ordinal_apoio(indice)}º apoio depois {_da_do(n['depois_de'])} {n['depois_de']}"


def _falta_desbloquear(indice):
    n = NUCLEOS[indice]
    if n["tipo"] == "principal":
        return f"Falta desbloquear o núcleo {n['rotulo']}"
    return f"Falta desbloquear o {_onde(indice)}"


def proximo_passo(nucleos, personagem, estado):
    estado = _normalizar_estado(estado)
    for i in range(TOTAL_DESPERTAR):
        if nucleos[i] is None:
            return _falta_desbloquear(i)
    ativos = list(range(TOTAL_DESPERTAR))
    if estado != "INEXISTENTE":
        if estado != "VERDADEIRO":
            return "Falta fazer a Libertação"
        for i in range(TOTAL_DESPERTAR, TOTAL_NUCLEOS):
            if nucleos[i] is None:
                return _falta_desbloquear(i)
        ativos = list(range(TOTAL_NUCLEOS))
    apoios = [i for i in ativos if NUCLEOS[i]["tipo"] == "apoio"]
    for i in apoios:
        if not nucleos[i].get("status"):
            return f"Anote o {_onde(i)}"
    for i in apoios:
        ideal = perfeito(personagem, i)
        if nucleos[i]["status"] != ideal:
            return (f"Troque o {_onde(i)}: "
                    f"{nome_status(nucleos[i]['status'])} → {nome_status(ideal)}")
    for i in apoios:
        if nucleos[i].get("cor") is None:
            return f"Anote a cor do {_onde(i)}"
        if nucleos[i].get("cor") != "ancestral":
            cor = NOMES_RARIDADES.get(nucleos[i].get("cor"), "sem cor")
            return f"O {_onde(i)} é {cor}: o máximo é Ancestral"
    return "Árvore perfeita"


def de_contadores(nucleo, libertacao_nucleos):
    """Arvore 'de mentirinha' para quem so tem os contadores: abre os N primeiros."""
    try:
        n_des = int(str(nucleo).split("/")[0].strip())
    except (ValueError, IndexError):
        n_des = 0
    try:
        n_lib = int(libertacao_nucleos)
    except (TypeError, ValueError):
        n_lib = 0
    n_des = max(0, min(TOTAL_DESPERTAR, n_des))
    n_lib = max(0, min(TOTAL_NUCLEOS - TOTAL_DESPERTAR, n_lib))
    saida = [None] * TOTAL_NUCLEOS
    for i in list(range(n_des)) + [TOTAL_DESPERTAR + k for k in range(n_lib)]:
        saida[i] = (_principal_aberto() if NUCLEOS[i]["tipo"] == "principal"
                    else _apoio_sem_dados())
    return saida


def nucleos_em_dia(texto, personagem, estado, nucleo=None, epicos=0,
                   libertacao_nucleos=None, libertacao_epicos=0):
    """(status certos?, tudo Epico+?) dos apoios DESBLOQUEADOS.

    Bloqueado nao conta (e outro filtro), nem a Libertacao que nao foi
    feita. Sem status anotado nao da para dizer que esta errado. O Epico+
    segue a pagina da arvore: enquanto a parte nao tem nenhuma cor anotada,
    vale o contador salvo.
    """
    nucleos = (ler(texto) if anotada(texto)
               else de_contadores(nucleo, libertacao_nucleos))
    partes = [(0, TOTAL_DESPERTAR, epicos)]
    if _libertacao_conta(estado):
        partes.append((TOTAL_DESPERTAR, TOTAL_NUCLEOS, libertacao_epicos))
    certos = tudo_epico = True
    for inicio, fim, salvo in partes:
        apoios = [(i, nucleos[i]) for i in range(inicio, fim)
                  if nucleos[i] is not None and NUCLEOS[i]["tipo"] == "apoio"]
        if any(p.get("status") and p["status"] != perfeito(personagem, i)
               for i, p in apoios):
            certos = False
        if any(p.get("cor") for _i, p in apoios):
            salvo = sum(1 for _i, p in apoios
                        if p.get("cor") in EPICOS_OU_MAIS)
        if salvo < len(apoios):
            tudo_epico = False
    return certos, tudo_epico


# ------------------------------------------------------------- desenho --
# Posicoes dos nucleos na tela do jogo (1920 de largura), na ordem do
# caminho. Despertar: principais numa linha (y 250) e, entre dois
# principais, 3 apoios em arco por cima (o 2o e o mais alto). Libertacao:
# sai do LV1 em diagonal para baixo; principais alternando alto/baixo e os
# apoios no meio da reta entre eles.
_X_PRINCIPAIS = [190, 480, 765, 1048]
_ARCO = [(85, 175), (147, 118), (207, 175)]
_LIBERTACAO = [(617, 390), (687, 458), (760, 535), (836, 458), (902, 390),
               (970, 458), (1045, 535), (1117, 458), (1187, 390)]


def posicoes():
    """As 22 posicoes (x, y) do jogo, na ordem de NUCLEOS."""
    saida = []
    for p, x in enumerate(_X_PRINCIPAIS):
        saida.append((float(x), 250.0))
        if p < 3:
            saida += [(float(x + dx), float(y)) for dx, y in _ARCO]
    saida += [(float(x), float(y)) for x, y in _LIBERTACAO]
    return saida


def posicoes_na_caixa(x0, y0, largura, altura, margem=0.0):
    """As posicoes do jogo encaixadas (mesma escala em x e y, centradas) na
    caixa; `margem` = folga nas bordas (o raio do maior losango)."""
    pontos = posicoes()
    xs, ys = [p[0] for p in pontos], [p[1] for p in pontos]
    lx, ly = max(xs) - min(xs), max(ys) - min(ys)
    escala = min((largura - 2 * margem) / lx, (altura - 2 * margem) / ly)
    dx = x0 + (largura - lx * escala) / 2 - min(xs) * escala
    dy = y0 + (altura - ly * escala) / 2 - min(ys) * escala
    return [(dx + x * escala, dy + y * escala) for x, y in pontos]
