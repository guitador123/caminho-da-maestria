# -*- coding: utf-8 -*-
"""
Visual Chase (item 39): a colecao de visuais da conta.

Cada visual completo (6 a 8 pecas) soma um pouco de um status. Aqui ficam as
regras, sem tela: os 12 status com o maximo de cada um, a leitura do que a
pessoa digita e o formato guardado em user_profiles.visual_chase:

    {"nivel": 142, "status": {"ataque": 700, "chance_critico": 1.5, ...}}
"""

import math

# (chave, nome, nome na faixa, maximo, percentual), na ordem do jogo
STATUS = [
    ("ataque", "Ataque", "Ataque", 800, False),
    ("defesa", "Defesa", "Defesa", 210, False),
    ("hp", "HP", "HP", 270, False),
    ("ataque_especial", "Ataque Especial", "Ataque Especial", 680, False),
    ("chance_critico", "Chance de Crítico", "Chance de Crítico", 1.5, True),
    ("dano_critico", "Dano Crítico", "Dano Crítico", 6.5, True),
    ("reducao_critico", "Redução de Dano Crítico Recebido",
     "Red. Dano Crítico", -4.0, True),
    ("recuperacao_hp", "Recuperação de HP", "Recuperação de HP", 10.0, True),
    ("recuperacao_mp", "Recuperação de MP/AP", "Recup. de MP/AP", 3.5, True),
    ("ganho_exp", "Ganho Adicional de EXP", "Ganho de EXP", 3.5, True),
    ("ganho_gp", "Ganho Adicional de GP", "Ganho de GP", 2.5, True),
    ("lanca_infernal", "Dano da Lança Infernal", "Lança Infernal", 250, False),
]
_POR_CHAVE = {s[0]: s for s in STATUS}
# o jogo nao diz o maximo do nivel: so evita um numero que nao cabe na tela
NIVEL_MAXIMO = 9999
# nivel em que cada insignia do jogo comeca (assets/visual_chase_<nivel>.png)
INSIGNIAS = (0, 75, 150, 300, 500, 700)


def _numero(valor):
    """float finito, ou None (bool, texto estranho, nan...)."""
    if isinstance(valor, bool):
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    return numero if math.isfinite(numero) else None


def _ajustar(chave, numero):
    """O numero no sinal e no tipo do status (sem conferir o maximo)."""
    maximo, percentual = _POR_CHAVE[chave][3:]
    numero = -abs(numero) if maximo < 0 else numero
    return (round(numero, 2) + 0.0) if percentual else int(round(numero))


def normalizar(dados):
    """Os dados do banco/copia sempre completos e dentro dos limites."""
    dados = dados if isinstance(dados, dict) else {}
    nivel = _numero(dados.get("nivel")) or 0
    lidos = dados.get("status")
    lidos = lidos if isinstance(lidos, dict) else {}
    status = {}
    for chave, _nome, _curto, maximo, _pct in STATUS:
        valor = _ajustar(chave, _numero(lidos.get(chave)) or 0)
        status[chave] = max(valor, maximo) if maximo < 0 else \
            min(max(valor, 0), maximo)
    return {"nivel": int(min(max(nivel, 0), NIVEL_MAXIMO)), "status": status}


def insignia(nivel):
    """O nivel inicial da insignia que o jogo mostra neste `nivel`."""
    return max((i for i in INSIGNIAS if i <= nivel), default=INSIGNIAS[0])


def ler_nivel(texto):
    """'142' -> (142, ''); senao (None, mensagem)."""
    texto = str(texto).strip()
    if not (texto.isascii() and texto.isdigit()):
        return None, "O nível da coleção é um número inteiro (ex.: 142)."
    valor = int(texto)
    if valor > NIVEL_MAXIMO:
        return None, f"O nível da coleção vai até {NIVEL_MAXIMO}."
    return valor, ""


def ler_valor(chave, texto):
    """O que a pessoa digitou -> (valor, '') ou (None, mensagem).

    Aceita '1,50', '1.5', '+1,50%' e vazio (0). Na reducao, 4 e -4 valem o
    mesmo."""
    _c, nome, _curto, maximo, percentual = _POR_CHAVE[chave]
    bruto = str(texto).replace("%", "").replace(" ", "").replace(",", ".")
    if bruto in ("", "+", "-"):
        return _ajustar(chave, 0), ""
    numero = _numero(bruto) if "_" not in bruto else None
    if numero is None:
        return None, f"{nome}: digite só o número (ex.: {formatar(chave, maximo)})."
    if not percentual and numero != int(numero):
        return None, f"{nome} é um número inteiro."
    if maximo > 0 and numero < 0:
        return None, f"{nome} não pode ser negativo."
    if round(abs(numero), 2) > abs(maximo):
        return None, f"O máximo de {nome} é {formatar(chave, maximo)}."
    return _ajustar(chave, numero), ""


def formatar(chave, valor):
    """1.5 -> '1,50%' ; 700 -> '700'."""
    if _POR_CHAVE[chave][4]:
        return f"{valor:.2f}%".replace(".", ",")
    return str(int(valor))


def completo(chave, valor):
    return valor == _POR_CHAVE[chave][3]


def fracao(chave, valor):
    """De 0 a 1, para a barrinha."""
    return min(1.0, abs(valor / _POR_CHAVE[chave][3]))


def completos(dados):
    """Quantos dos 12 status estao no maximo."""
    return sum(completo(c, v) for c, v in dados["status"].items())
