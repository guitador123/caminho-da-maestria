"""
Edicao rapida do Despertar e da Libertacao (11/12).

    python teste_despertar.py [email] [senha]

Abre o app de verdade e:
  1. clica no bloco DESPERTAR do 1o card: abre a edicao rapida (e so ela)
  2. "-" nos Nucleos do Despertar: o card mostra o valor novo na hora
  3. "+" volta; "Completar tudo" poe tudo no maximo
  4. a seta passa para o personagem seguinte sem fechar
  5. tira um print da janela (para conferir o visual)
Nada e salvo no banco: no fim os valores voltam ao que eram e a janela e
fechada sem salvar.
"""

import _raiz  # noqa: F401  (coloca src/ no sys.path)
import os
import sys
import time

import auth
from app_grandchase import GrandChaseApp
from config_app import ABA_GERAL
from credenciais_teste import conta_teste


def _esperar(app, segundos):
    fim = time.time() + segundos
    while time.time() < fim:
        app.update()
        time.sleep(0.02)


def _clicar(app, tag):
    """Clique de verdade (evento do Tk) no meio do 1o item da tag."""
    itens = app.canvas.find_withtag(tag)
    x1, y1, x2, y2 = app.canvas.bbox(itens[0])
    altura = app.canvas.winfo_height()
    app.canvas.yview_moveto(max(0, y1 - altura / 3) /
                            float(app.canvas.bbox("all")[3]))
    _esperar(app, 0.3)
    x = (x1 + x2) / 2 - app.canvas.canvasx(0)
    y = (y1 + y2) / 2 - app.canvas.canvasy(0)
    app.canvas.event_generate("<Button-1>", x=int(x), y=int(y))
    app.canvas.event_generate("<ButtonRelease-1>", x=int(x), y=int(y))
    _esperar(app, 0.8)


def _texto_do_card(app, nome):
    card = next(c for c in app.cards_personagem if c.dados.get("nome") == nome)
    return " ".join(app.canvas.itemcget(i, "text")
                    for i in app.canvas.find_withtag(card.tag)
                    if app.canvas.type(i) == "text")


def main(argv):
    email, senha = conta_teste(argv)
    sb, resp = auth.login(email, senha)
    user = getattr(resp, "user", None)
    if user is None:
        print("FALHA NO LOGIN")
        return 1
    app = GrandChaseApp(user=user, supabase=sb)
    _esperar(app, 1.5)
    from janela_despertar import JanelaDespertar
    from janela_personagem import JanelaPersonagem
    original = app.dfs[ABA_GERAL].copy()
    salvamentos = []
    app.salvar_supabase = lambda: salvamentos.append(1)     # nada vai ao banco
    falhas = []
    janela = None
    try:
        card = app.cards_personagem[0]
        nome = card.dados["nome"]
        print(f"1) clique no DESPERTAR do {nome}")
        _clicar(app, f"{card.tag}_despertar")
        abertas = [w for w in app.winfo_children()
                   if isinstance(w, JanelaDespertar) and w.winfo_exists()]
        if not abertas:
            falhas.append("o clique nao abriu a edicao rapida")
            return 1
        janela = abertas[-1]
        if [w for w in app.winfo_children() if isinstance(w, JanelaPersonagem)]:
            falhas.append("abriu TAMBEM a edicao do personagem")
        print(f"   OK: {janela.titulo.cget('text')}")

        print("2) '-' e '+' nos Nucleos do Despertar")
        antes = janela.contador("nucleo")
        janela.somar("nucleo", -1 if antes > 0 else 1)
        _esperar(app, 0.4)
        depois = janela.contador("nucleo")
        if depois == antes:
            falhas.append("o contador nao mudou")
        elif f"Núcleos: {depois}/13" not in _texto_do_card(app, nome):
            falhas.append(f"o card nao mostra {depois}/13")
        else:
            print(f"   OK: {antes} -> {depois} (card na hora)")

        print("3) Completar tudo")
        janela.completar_tudo()
        _esperar(app, 0.4)
        texto = _texto_do_card(app, nome)
        if "Núcleos: 13/13 · Épicos+: 9/9" not in texto or \
                "Núcleos: 9/9 · Épicos+: 4/4" not in texto:
            falhas.append("o card nao ficou no maximo")
        else:
            print("   OK: 13/13 · 9/9 e 9/9 · 4/4")
        if not app.modified:
            falhas.append("a conta nao foi marcada como alterada")

        print("4) seta para o seguinte")
        janela._andar(1)
        _esperar(app, 0.3)
        seguinte = app.cards_personagem[1].dados["nome"]
        if janela.nome != seguinte:
            falhas.append(f"a seta foi para {janela.nome} (esperado {seguinte})")
        else:
            print(f"   OK: {janela.nome}")
        janela._andar(-1)
        _esperar(app, 0.3)

        saida = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "..", "..", "_capturas", "despertar_janela.png")
        try:
            from PIL import ImageGrab
            janela.attributes("-topmost", True)
            janela.lift()
            _esperar(app, 0.8)
            x, y = janela.winfo_rootx(), janela.winfo_rooty()
            ImageGrab.grab((x, y, x + janela.winfo_width(),
                            y + janela.winfo_height()),
                           all_screens=True).save(saida)
            print(f"5) print: {os.path.normpath(saida)}")
        except Exception as erro:
            print(f"5) sem print: {erro}")
    finally:
        if janela is not None and janela.winfo_exists():
            janela.mudou = False                 # fecha sem salvar
            janela.fechar()
        app.dfs[ABA_GERAL] = original
        app.modified = False
        app.destroy()

    if salvamentos:
        falhas.append("chamou o salvamento (o teste nao fecha salvando)")
    if falhas:
        print("\nFALHOU:")
        for f in falhas:
            print("  -", f)
        return 1
    print("\nDESPERTAR OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
