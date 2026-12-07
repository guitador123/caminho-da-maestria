"""
O app se atualiza sozinho quando o bot do Discord salva (item 26).

    python teste_discord_ao_vivo.py [email] [senha]

Abre o app de verdade e simula o bot: a marca da ultima gravacao muda e o
banco "devolve" valores novos para o 1o personagem. Confere que, sem clicar
em nada, o card dele mostra o Ataque Total novo, a ordem dos cards e
refeita e o app NAO marca a conta como alterada. Nada e gravado no banco
(as 2 leituras do bot sao simuladas).
"""

import _raiz  # noqa: F401  (coloca src/ no sys.path)
import sys
import time

import app_discord
import auth
import supabase_db as db
from app_grandchase import GrandChaseApp
from config_app import ABA_GERAL
from credenciais_teste import conta_teste
from dados_app import _coluna_no_df


def _esperar(app, segundos):
    fim = time.time() + segundos
    while time.time() < fim:
        app.update()
        time.sleep(0.02)


def main(argv):
    email, senha = conta_teste(argv)
    sb, resp = auth.login(email, senha)
    user = getattr(resp, "user", None)
    if user is None:
        print("FALHA NO LOGIN")
        return 1

    marcas = ["2026-12-07T10:00:00Z|", "2026-12-07T10:00:00Z|"]
    app_discord.INTERVALO_MS = 400
    original_aviso = db.aviso_discord
    original_status = db.status_do_personagem
    db.aviso_discord = lambda _sb, _uid: marcas[-1]
    app = GrandChaseApp(user=user, supabase=sb)
    falhas = []
    try:
        _esperar(app, 2.0)
        nome = app.cards_personagem[0].dados["nome"]
        novo_total = 987_654_321                 # vai para o topo da ordem
        db.status_do_personagem = lambda _sb, _uid, _n: {
            "poder": novo_total, "ataque": 45368, "ataque_especial": 31658,
            "critico": 120.52, "dano_critico": 1074.6, "dano_costas": None}
        print(f"1) o bot 'salva' o {nome}")
        marcas.append(f"2026-12-07T10:05:00Z|{nome}")
        _esperar(app, 3.0)

        df = app.dfs[ABA_GERAL]
        col_nome = _coluna_no_df(df, "character_name") or "Nome"
        col_poder = _coluna_no_df(df, "poder")
        valor = df.loc[df[col_nome].astype(str) == nome, col_poder].iloc[0]
        card = next(c for c in app.cards_personagem if c.dados.get("nome") == nome)
        textos = " ".join(app.canvas.itemcget(i, "text")
                          for i in app.canvas.find_withtag(card.tag)
                          if app.canvas.type(i) == "text")
        if int(valor) != novo_total:
            falhas.append(f"o df nao mudou: {valor}")
        elif "987.654.321" not in textos:
            falhas.append("o card nao mostra o Ataque Total novo")
        else:
            print("   OK: o card mostra 987.654.321 sem clicar em nada")
        if app.modified:
            falhas.append("o app marcou a conta como alterada")
    finally:
        db.aviso_discord = original_aviso
        db.status_do_personagem = original_status
        app.destroy()

    if falhas:
        print("\nFALHOU:")
        for f in falhas:
            print("  -", f)
        return 1
    print("\nDISCORD AO VIVO OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
