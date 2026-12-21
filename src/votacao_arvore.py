"""Junta varias leituras da arvore (leitor_arvore.ler_arvore) em uma so.

Os flocos de neve animados do jogo estragam linhas diferentes a cada leitura,
entao votamos entre as leituras para recuperar o estado real da arvore.
"""

TOTAL_NUCLEOS = 22
INDICE_LIBERTACAO = 13


def _chave_abertos(nucleos):
    """Assinatura do conjunto de posicoes abertas: ((indice, apoio), ...)."""
    abertos = []
    for i in range(TOTAL_NUCLEOS):
        pos = nucleos[i] if i < len(nucleos) else None
        if pos is None:
            continue
        abertos.append((i, bool(pos.get("apoio"))))
    return tuple(abertos)


def _mais_frequente(itens, minimo):
    """Valor mais frequente; None se nao atingir minimo ou houver empate."""
    if not itens:
        return None
    contagem = {}
    for item in itens:
        contagem[item] = contagem.get(item, 0) + 1
    maior = max(contagem.values())
    if maior < minimo:
        return None
    vencedores = [item for item, n in contagem.items() if n == maior]
    if len(vencedores) != 1:
        return None
    return vencedores[0]


def juntar(leituras, minimo=2):
    """Combina leituras da arvore e devolve o estado votado, ou None.

    Cada leitura e {"nucleos": [...22...], "libertacao_aberta": bool}.
    Leituras None (ou sem nucleos) sao ignoradas. Usa o conjunto de posicoes
    abertas mais comum; cada campo so e confirmado se o valor mais frequente
    entre as leituras escolhidas aparecer pelo menos `minimo` vezes e sem
    empate no topo.
    """
    validas = []
    for leitura in leituras or []:
        if not isinstance(leitura, dict):
            continue
        nucleos = leitura.get("nucleos")
        if not isinstance(nucleos, (list, tuple)):
            continue
        validas.append(nucleos)

    if minimo < 1 or len(validas) < minimo:
        return None

    por_chave = {}
    ordem = []
    for nucleos in validas:
        chave = _chave_abertos(nucleos)
        if chave not in por_chave:
            por_chave[chave] = []
            ordem.append(chave)
        por_chave[chave].append(nucleos)

    campeao = None
    maior = 0
    for chave in ordem:
        n = len(por_chave[chave])
        if n > maior:
            maior = n
            campeao = chave
    if maior < minimo:
        return None

    escolhidas = por_chave[campeao]
    mapa = dict(campeao)
    saida = [None] * TOTAL_NUCLEOS
    completa = True

    for i in range(TOTAL_NUCLEOS):
        if i not in mapa:
            continue
        if not mapa[i]:
            saida[i] = {"apoio": False}
            continue

        pares = []
        cores = []
        for nucleos in escolhidas:
            pos = nucleos[i] if i < len(nucleos) else None
            if not isinstance(pos, dict):
                continue
            status = pos.get("status")
            valor = pos.get("valor")
            if status is not None and valor is not None:
                pares.append((status, valor))
            cor = pos.get("cor")
            if cor is not None:
                cores.append(cor)

        par = _mais_frequente(pares, minimo)
        cor = _mais_frequente(cores, minimo)
        if par is None:
            status, valor = None, None
        else:
            status, valor = par
        if par is None or cor is None:
            completa = False
        saida[i] = {"apoio": True, "status": status, "valor": valor,
                    "cor": cor}

    # aberta = algum nucleo de baixo aberto (principal ou apoio)
    libertacao = any(i in mapa for i in range(INDICE_LIBERTACAO, TOTAL_NUCLEOS))
    return {"nucleos": saida, "libertacao_aberta": libertacao,
            "completa": completa}


def confirmada(resultado):
    """True se o resultado existe e esta completo."""
    return bool(resultado) and bool(resultado.get("completa"))
