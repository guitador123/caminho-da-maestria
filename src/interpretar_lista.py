"""Interpretador das linhas da lista da arvore (OCR ou IA).

Modulo puro: recebe as linhas de texto da coluna da direita e devolve
os valores dos principais e (status, valor) de cada apoio, sem Tk nem banco.
"""
import difflib
import re
import unicodedata

import arvore_despertar

_VALORES_PRINCIPAIS = {50, 75, 100, 150, 200}
_SIMILARIDADE_MIN = 0.6
_MARGEM_MIN = 0.1
_ALIAS_DANO_COSTAS = "Ataques pelas costas aumentam em"
_FORMATO_PERCENTUAL = re.compile(r"^\d{1,2}\.\d{2}$")
_FORMATO_INTEIRO = re.compile(r"^\d+$")
_AUMENTAM_EM = re.compile(r"\s+aumentam\s+em\s+", re.IGNORECASE)
_BOLETIM = "•·*-–—>»◦"
_LETRA_DIGITO = {"A": "4", "O": "0", "o": "0", "D": "0", "l": "1", "I": "1",
                 "|": "1", "S": "5", "s": "5", "B": "8", "Z": "2", "z": "2"}


def _sem_acento(texto):
    decomposto = unicodedata.normalize("NFKD", str(texto))
    return "".join(c for c in decomposto if not unicodedata.combining(c))


def _normalizar(texto):
    texto = _sem_acento(texto).lower()
    # o OCR do Windows le "MP/AP" como "MPIAP"
    texto = texto.replace("mpiap", "mp/ap")
    return " ".join(texto.split())


def _limpar_linha(linha):
    return str(linha).strip().lstrip(_BOLETIM + " \t").strip()


def _e_linha(texto):
    """Linha de verdade da lista (e nao um pedaco solto que o OCR tirou de
    um floco de neve, como "4."): pelo menos 3 letras."""
    return sum(1 for c in str(texto) if c.isalpha()) >= 3


def indices(linhas):
    """(indices das linhas de principal, indices das de apoio) em `linhas`,
    pelos cabecalhos "[Nucleo Principal]" e "[Nucleo de Apoio]" (sem acento,
    sem maiuscula; o OCR as vezes troca o "N" por outra letra, por isso so
    "cleo principal"/"cleo de apoio"). None sem o cabecalho de principal."""
    normalizadas = [_normalizar(l) for l in linhas]
    i_principal = i_apoio = None
    for i, texto in enumerate(normalizadas):
        if i_principal is None and "cleo principal" in texto:
            i_principal = i
        elif i_principal is not None and "cleo de apoio" in texto:
            i_apoio = i
            break
    if i_principal is None:
        return None
    fim = i_apoio if i_apoio is not None else len(linhas)
    principais = [i for i in range(i_principal + 1, fim) if _e_linha(linhas[i])]
    apoios = ([] if i_apoio is None else
              [i for i in range(i_apoio + 1, len(linhas)) if _e_linha(linhas[i])])
    return principais, apoios


def separar(linhas):
    """As linhas de principal e as de apoio, pelos cabecalhos.

    None se nao achar o cabecalho de principal.
    """
    achados = indices(linhas)
    if achados is None:
        return None
    principais, apoios = achados
    return [linhas[i] for i in principais], [linhas[i] for i in apoios]


def valor_principal(linha):
    """O valor de um principal ("Ataque + 50" -> 50); so 50, 75, 100, 150, 200."""
    texto = _limpar_linha(linha)
    m = re.search(r"\+\s*(\d+)\s*$", texto)
    if not m:
        return None
    valor = int(m.group(1))
    return valor if valor in _VALORES_PRINCIPAIS else None


# como o jogo escreve na lista da direita, quando difere do nome da escolha
_NOMES_NA_LISTA = {
    "dano_costas": [_ALIAS_DANO_COSTAS],
    "chance_critico": ["Acerto Crítico"],       # visto em 21/12
}


def _formas_do_status(chave, nome):
    return [_normalizar(nome)] + [_normalizar(n) for n in _NOMES_NA_LISTA.get(chave, [])]


def _separar_nome_valor(linha):
    texto = _limpar_linha(linha)
    m = _AUMENTAM_EM.search(texto)
    if m:
        return texto[:m.start()].strip(), texto[m.end():].strip()
    if "+" in texto:
        nome, valor = texto.rsplit("+", 1)
        return nome.strip(), valor.strip()
    return None, None


def _ler_valor(texto):
    """(valor, percentual) ou (None, None)."""
    texto = texto.strip()
    percentual = texto.endswith("%")
    if percentual:
        texto = texto[:-1].strip()
    texto = texto.replace(",", ".")
    # letras que o OCR do Windows confunde com digitos ("22A1%" = 22.41%)
    if any(c.isdigit() for c in texto):
        texto = "".join(_LETRA_DIGITO.get(c, c) for c in texto)
    if percentual and _FORMATO_INTEIRO.match(texto) and len(texto) in (3, 4):
        texto = texto[:-2] + "." + texto[-2:]
    if percentual:
        if not _FORMATO_PERCENTUAL.match(texto):
            return None, None
    elif not _FORMATO_INTEIRO.match(texto):
        return None, None
    valor = float(texto)
    if not 0 < valor:
        return None, None
    return valor, percentual


def ler_apoio(linha, lista):
    """(chave do status, valor) da linha de apoio na lista ("A", "B" ou "C").

    Sem certeza (nome ou valor): (None, None).
    """
    if lista not in arvore_despertar.LISTAS:
        return None, None
    nome, texto_valor = _separar_nome_valor(linha)
    if nome is None or texto_valor is None:
        return None, None
    nome_norm = _normalizar(nome)
    if not nome_norm:
        return None, None
    valor, percentual = _ler_valor(texto_valor)
    if valor is None:
        return None, None
    candidatos = []
    descartado = 0.0     # o nome mais parecido entre os recusados pelo minimo
    for chave, nome_status, minimo, maximo, eh_percentual in arvore_despertar.LISTAS[lista]:
        if bool(eh_percentual) != percentual:
            continue
        if not (0 < valor <= maximo):
            continue
        # o minimo da lista nao e garantido (o jogo mostra 0,68% numa faixa
        # 1,02 ~ 3,00), mas menos da metade dele nao e daquele status:
        # "Acerto Critico + 1.64%" nao pode virar Dano Critico (10,17 ~ 27)
        if valor < minimo * 0.5:
            descartado = max(descartado, max(
                difflib.SequenceMatcher(None, nome_norm, f).ratio()
                for f in _formas_do_status(chave, nome_status)))
            continue
        formas = _formas_do_status(chave, nome_status)
        semelhanca = max(
            difflib.SequenceMatcher(None, nome_norm, forma).ratio()
            for forma in formas
        )
        candidatos.append((semelhanca, chave, formas))
    if not candidatos:
        return None, None
    candidatos.sort(key=lambda c: c[0], reverse=True)
    melhor, chave, formas = candidatos[0]
    if descartado >= melhor:
        # o texto fala de um status cujo valor nao cabe: sem certeza
        return None, None
    segundo = candidatos[1][0] if len(candidatos) > 1 else 0.0
    if melhor >= _SIMILARIDADE_MIN and melhor - segundo >= _MARGEM_MIN:
        return chave, valor
    if len(candidatos) == 1 and any(f.startswith(nome_norm) for f in formas):
        return chave, valor
    # nome cortado pelo OCR ("Recuperacao + 2.00%" serve para HP e para
    # MP/AP): desempata pela faixa que o jogo mostra na lista (o minimo nao
    # e garantido, mas so um dos candidatos com o prefixo tem o valor nela)
    com_prefixo = [c for c in candidatos if any(f.startswith(nome_norm) for f in c[2])]
    if len(nome_norm) >= 5 and len(com_prefixo) > 1:
        dentro = [c for c in com_prefixo if _na_faixa(lista, c[1], valor)]
        if len(dentro) == 1:
            return dentro[0][1], valor
    return None, None


def _na_faixa(lista, chave, valor):
    for c, _nome, minimo, maximo, _p in arvore_despertar.LISTAS[lista]:
        if c == chave:
            return minimo <= valor <= maximo
    return False
