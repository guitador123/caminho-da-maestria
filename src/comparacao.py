# -*- coding: utf-8 -*-
"""
Comparar um personagem de um membro da guilda com o seu (item 31): regras
puras, sem Tk.

  - so o mesmo personagem (o Uno da pessoa x o seu Uno);
  - so quando OS DOIS tem alguma informacao nele (o Level Chaser e a colecao
    nao contam: sao da conta inteira);
  - quem esta na frente: so onde mais e melhor e os dois preencheram. Os
    fragmentos do Void, os acessorios e as semanais aparecem sem vencedor.

Os `dados` sao os do card (GrandChaseApp._dados_personagem).
"""

from card_personagem import (ACESSORIOS_CARD, DUNGEONS, LIBERTA_EPICOS_MAX,
                             LIBERTA_NUCLEOS_MAX, PECAS_VOID, TORRE_MAX,
                             _fracao)
from dados_app import (PECAS_COM_CARTAS, STATUS_PERSONAGEM, _decimal, _num,
                       _verdadeiro, coluna_pedra, formatar_percentual,
                       ler_pedra, ler_pet, ler_titulos)
from opcoes import normalizar

VAZIO = "—"
SIM, NAO = "Sim", "Não"
_CONTADORES = [
    # (chave no card, rotulo)
    ("vazio_uni", "Void Unificado"),
    ("vazio_apo", "Void Apocalipse"),
    ("nucleos_dimensionais", "Núcleos Dimensionais"),
    ("fragmento_vazio_disperso", "Fragmento do Vazio Disperso"),
]


def _preenchido(valor):
    """O texto/numero guarda alguma informacao? ("", 0, "FALSO", "0 / 30"
    e "nan" = nao)."""
    if valor is None or isinstance(valor, bool):
        return bool(valor)
    if isinstance(valor, (int, float)):
        return valor == valor and valor > 0
    texto = str(valor).strip()
    if texto.lower() in ("", "nan", "none", "falso", "false", "não", "nao"):
        return False
    if texto.replace("/", "").replace(" ", "").isdigit():
        return _fracao(texto)[0] > 0
    return any(c.isalnum() for c in texto)


def tem_informacao(dados):
    """A pessoa preencheu algo nesse personagem?"""
    dados = dados or {}
    simples = (["poder", "torre", "nucleo", "nucleos_epicos", "libertacao",
                "libertacao_nucleos", "libertacao_epicos", "pet", "titulo"]
               + [c for c, _r in _CONTADORES]
               + [s[0] for s in STATUS_PERSONAGEM])
    if any(_preenchido(dados.get(c)) for c in simples):
        return True
    return any(_preenchido(v) for grupo in ("pecas", "acessorios", "semanais")
               for v in (dados.get(grupo) or {}).values())


def pode_comparar(meus, deles):
    return tem_informacao(meus) and tem_informacao(deles)


def _milhar(numero):
    return f"{numero:,}".replace(",", ".")


def _linha(rotulo, meu, dele, vencedor=0, diferenca=""):
    """vencedor: 1 = voce, -1 = a outra pessoa, 0 = empate/nao se aplica."""
    return {"rotulo": rotulo, "meu": meu, "dele": dele, "vencedor": vencedor,
            "diferenca": diferenca}


def _numeros(rotulo, a, b, formatar, disputa=True, faltou_conta=False):
    """Linha de dois numeros. 0 = nao preenchido (so vale como 0 de verdade
    com faltou_conta=True, ex.: o andar da Torre)."""
    vale = faltou_conta or (a > 0 and b > 0)
    vencedor = ((a > b) - (a < b)) if disputa and vale else 0
    return _linha(rotulo,
                  formatar(a) if a > 0 or faltou_conta else VAZIO,
                  formatar(b) if b > 0 or faltou_conta else VAZIO,
                  vencedor,
                  "+" + formatar(round(abs(a - b), 2)) if vencedor else "")


def _status(meus, deles):
    linhas = [_numeros("Ataque Total", _num(meus.get("poder")),
                       _num(deles.get("poder")), _milhar)]
    for chave, _coluna, rotulo, tipo in STATUS_PERSONAGEM:
        if tipo == "percentual":
            linhas.append(_numeros(rotulo.replace(" %", ""),
                                   _decimal(meus.get(chave)),
                                   _decimal(deles.get(chave)),
                                   formatar_percentual))
        else:
            linhas.append(_numeros(rotulo, _num(meus.get(chave)),
                                   _num(deles.get(chave)), _milhar))
    return linhas


def _progresso(meus, deles):
    def de(total):
        return lambda n: f"{n} / {total}"

    def fracao(rotulo, chave, total):
        linha = _numeros(rotulo, _fracao(meus.get(chave))[0],
                         _fracao(deles.get(chave))[0], de(total),
                         faltou_conta=True)
        return _sem_total(linha)

    def _sem_total(linha):
        linha["diferenca"] = linha["diferenca"].split(" / ")[0]
        return linha

    def maior_total(chave):
        return max(_fracao(meus.get(chave))[1], _fracao(deles.get(chave))[1])

    linhas = [fracao("Andar da Torre", "torre", TORRE_MAX)]
    for rotulo, chave in (("Despertar: Núcleos", "nucleo"),
                          ("Despertar: Épicos+", "nucleos_epicos")):
        total = maior_total(chave)
        if total:
            linhas.append(fracao(rotulo, chave, total))
    for rotulo, chave, total in (
            ("Libertação: Núcleos", "libertacao_nucleos", LIBERTA_NUCLEOS_MAX),
            ("Libertação: Épicos+", "libertacao_epicos", LIBERTA_EPICOS_MAX)):
        linhas.append(_sem_total(_numeros(
            rotulo, _num(meus.get(chave)), _num(deles.get(chave)), de(total),
            faltou_conta=True)))
    for chave, rotulo in _CONTADORES:
        linhas.append(_numeros(rotulo, _num(meus.get(chave)),
                               _num(deles.get(chave)), _milhar, disputa=False))
    return linhas


def _equipamentos(meus, deles):
    a, b = meus.get("pecas") or {}, deles.get("pecas") or {}

    def total(pecas):
        return sum(_verdadeiro(pecas.get(c)) for c, _r in PECAS_VOID)

    linha = _numeros("Peças do Void", total(a), total(b),
                     lambda n: f"{n} / {len(PECAS_VOID)}", faltou_conta=True)
    linha["diferenca"] = linha["diferenca"].split(" / ")[0]
    linhas = [linha]
    for chave, rotulo in PECAS_VOID:
        lados = []
        for pecas in (a, b):
            tem = _verdadeiro(pecas.get(chave))
            nivel = (ler_pedra(pecas.get(normalizar(coluna_pedra(chave))))[0]
                     if tem and chave in PECAS_COM_CARTAS else None)
            texto = VAZIO if not tem else SIM if nivel is None else f"{SIM}  ·  pedra +{nivel}"
            lados.append((tem, nivel, texto))
        (tem_a, nivel_a, texto_a), (tem_b, nivel_b, texto_b) = lados
        vencedor, diferenca = int(tem_a) - int(tem_b), ""
        if tem_a and tem_b and nivel_a is not None and nivel_b is not None:
            vencedor = (nivel_a > nivel_b) - (nivel_a < nivel_b)
            diferenca = f"+{abs(nivel_a - nivel_b)}" if vencedor else ""
        linhas.append(_linha(rotulo, texto_a, texto_b, vencedor, diferenca))
    return linhas


def _acessorios(meus, deles):
    a, b = meus.get("acessorios") or {}, deles.get("acessorios") or {}

    def texto(valor):
        return str(valor).strip() if _preenchido(valor) else VAZIO

    # sem a cor da raridade do card: aqui o verde e "na frente"
    linhas = [_linha(rotulo, texto(a.get(chave)), texto(b.get(chave)))
              for chave, rotulo in ACESSORIOS_CARD]

    def titulo(dados):
        titulos = ler_titulos(dados.get("titulo"))
        if not titulos:
            return VAZIO
        mais = f"  +{len(titulos) - 1}" if len(titulos) > 1 else ""
        return titulos[0] + mais

    def pet(dados):
        temporada, nome = ler_pet(dados.get("pet"))
        if temporada is None:
            return VAZIO
        return f"Temporada {temporada}" + (f"  ·  {nome}" if nome else "")

    linhas.append(_linha("Título", titulo(meus), titulo(deles)))
    linhas.append(_linha("Pet de recompensa", pet(meus), pet(deles)))
    return linhas


def _semanais(meus, deles):
    a, b = meus.get("semanais") or {}, deles.get("semanais") or {}
    return [_linha(rotulo,
                   "Feita" if _verdadeiro(a.get(chave)) else VAZIO,
                   "Feita" if _verdadeiro(b.get(chave)) else VAZIO)
            for chave, rotulo in DUNGEONS]


def comparar(meus, deles):
    """[(titulo da secao, [linhas])], na ordem da tela."""
    return [("STATUS", _status(meus, deles)),
            ("PROGRESSO", _progresso(meus, deles)),
            ("EQUIPAMENTOS DO VOID", _equipamentos(meus, deles)),
            ("ACESSÓRIOS, TÍTULO E PET", _acessorios(meus, deles)),
            ("DUNGEONS DA SEMANA", _semanais(meus, deles))]


def placar(secoes):
    """(em quantas linhas voce esta na frente, em quantas a pessoa esta)."""
    vencedores = [l["vencedor"] for _t, linhas in secoes for l in linhas]
    return vencedores.count(1), vencedores.count(-1)
