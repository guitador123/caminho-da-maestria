"""
Registra (ou atualiza) os comandos do bot no Discord (item 26).

    python scripts/registrar_comandos_discord.py

Pede o "Application ID" e o token do bot (Discord Developer Portal) sem
mostrar o token na tela; tambem le DISCORD_APP_ID / DISCORD_BOT_TOKEN do
ambiente. Nada e gravado em arquivo. Rode de novo sempre que mudar a lista.

Comandos:
  /vincular codigo:<6 digitos>
  /status <personagem> print:<imagem>   (1 subcomando por personagem: /status uno)

O Discord aceita no maximo 25 subcomandos num comando: o jogo tem 25
personagens hoje. Um 26o precisa ir para outro comando.
"""

import getpass
import json
import os
import re
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "src"))
from opcoes import PERSONAGENS  # noqa: E402

LIMITE_SUBCOMANDOS = 25
NOME_VALIDO = re.compile(r"^[a-z0-9_-]{1,32}$")


def comandos():
    """A lista de comandos no formato da API do Discord."""
    if len(PERSONAGENS) > LIMITE_SUBCOMANDOS:
        raise SystemExit(f"{len(PERSONAGENS)} personagens: o Discord aceita "
                         f"so {LIMITE_SUBCOMANDOS} subcomandos no /status")
    subcomandos = []
    for nome in PERSONAGENS:
        subcomandos.append({
            "type": 1,                                    # subcomando
            "name": nome.lower(),
            "description": f"Atualizar o {nome} com o print da tela de Status",
            "options": [{
                "type": 11,                               # anexo
                "name": "print",
                "description": "Print da janela Status do jogo",
                "required": True,
            }],
        })
    return [
        {
            "name": "vincular",
            "description": "Ligar o seu Discord à sua conta do Caminho da Maestria",
            "options": [{
                "type": 3, "name": "codigo", "required": True,
                "description": "O código de 6 dígitos (app: Minha conta → Discord)",
                "min_length": 6, "max_length": 7,
            }],
        },
        {
            "name": "status",
            "description": "Atualizar um personagem com o print da tela de Status",
            "options": subcomandos,
        },
    ]


def main():
    app_id = os.environ.get("DISCORD_APP_ID") or input("Application ID: ").strip()
    token = (os.environ.get("DISCORD_BOT_TOKEN")
             or getpass.getpass("Token do bot (nao aparece ao digitar): ").strip())
    if not app_id.isdigit() or not token:
        raise SystemExit("Application ID ou token vazio.")
    pedido = urllib.request.Request(
        f"https://discord.com/api/v10/applications/{app_id}/commands",
        data=json.dumps(comandos()).encode("utf-8"), method="PUT",
        headers={"Authorization": f"Bot {token}",
                 "Content-Type": "application/json",
                 "User-Agent": "DiscordBot (caminho-da-maestria, 1.0)"})
    try:
        with urllib.request.urlopen(pedido, timeout=30) as resposta:
            nomes = [c["name"] for c in json.load(resposta)]
    except urllib.error.HTTPError as erro:
        raise SystemExit(f"Discord recusou ({erro.code}): "
                         f"{erro.read().decode('utf-8', 'replace')[:500]}")
    print(f"OK: comandos registrados: {', '.join('/' + n for n in nomes)}")
    print("(podem levar alguns minutos para aparecer no Discord)")


if __name__ == "__main__":
    main()
